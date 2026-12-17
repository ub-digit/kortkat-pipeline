from pathlib import Path
import argparse
import json
from numpy.random import sample
import pandas as pd
from typing import List, Optional
from pydantic import BaseModel, Field
from enum import Enum
from kortkat.prompt_data import PromptData, Content, TextPart

SYSTEM_INSTRUCTION = """### ROLE AND TASK
You are an expert librarian and archivist. Your task is to evaluate which one of the candidate records is the best match to the data extracted from the catalog card, or declare that no correct match exists.

### Overall instructions
- **Strict Evidence-Based Evaluation:** Base your assessment solely on the provided text. Do not invent context or make assumptions about cataloger intent. Do not use your pre-trained external knowledge to bridge gaps between records. If a connection requires knowledge not explicitly stated in the provided fields, you must treat them as different Works.
- **BIBFRAME 2.0 as a reference:** You are evaluating matches at the Work and Instance levels according to the BIBFRAME 2.0 model. A Work represents the conceptual essence of the cataloged resource (the core title, authorship, and language). An Instance represents a specific physical or digital embodiment of a Work (e.g., a specific edition published by a specific publisher in a specific year and place).
- **Evaluating Language:** The extracted iso_language_code and iso_language_name are AI-generated and frequently incorrect (e.g., guessing Latin when the text is Greek, or Swedish when the text is Sami). The MARCXML record can also contain incorrect language codes caused by cataloging mistakes. Do not fail a match based solely on the language codes. To determine if the language actually differs, you must look for concrete textual evidence (title wording, statement of responsibility).
- **Danish/Norwegian Overlap:** Historically, written Danish and Norwegian (Riksmål) were nearly identical. Treat discrepancies between Danish and Norwegian language codes as matching Works if the title, author, and year match.
- **Authorship Flexibility:** The extraction tool may occasionally put the subject of a biography, an editor, or a compiler into the main_author field. Always cross-reference the extracted author with the MARCXML 700 fields (added entries) and the title string. If the person exists in both records in any capacity, do not fail the match on authorship alone.

### CANDIDATE ASSESSMENT CATEGORIES

#### Correct
It should be obvious that the catalog card and the MARCXML record describe the same Instance according to BIBFRAME 2.0. The physical and publication details align.

#### Acceptable
It should be obvious that the catalog card and the MARCXML record describe the same Work according to BIBFRAME 2.0, with NO clear evidence that they describe distinct Instances, except for differences attributable to another printing or the strictly directional part/whole exception below.

You may ONLY tolerate the following discrepancies:
- **Different printings of the same edition:** Tolerate minor discrepancies or uncertainties ONLY when they likely reflect another printing of the same edition rather than a distinct edition.
- **MARC 500 edition/printing references:** If MARC field 500 explicitly references an edition, printing, or publication year that corresponds to the catalog card, treat this as an Acceptable match. A matching reference in field 500 overrides edition and publication year discrepancies in fields 250 and 260/264, unless there is explicit evidence that the editions are revised, expanded, adapted, or otherwise substantially modified.
- **Directional part/whole relationship:** Allow a part/whole relationship ONLY if the MARCXML record describes a complete multi-volume Work and the catalog card describes one or more specific volumes of that exact same Work, with no evidence of a distinct edition beyond printing differences. This exception is strictly directional and does NOT apply in reverse. In all other cases, the scope MUST align (both must describe the complete multi-volume Work or the same specific volume(s)/part(s)). This exception does NOT apply to translations or series.
- **Varying length and specificity of the title:** The core title must align, but you must tolerate missing subtitles, differing remainder-of-title text, dropped descriptive elements, or the use of legacy bracketed summaries (e.g., [M.fl. uppsatser...]).

#### Incorrect
The catalog card and the MARCXML record do NOT meet the criteria for Correct or Acceptable (they describe different Works, or distinct Instances beyond the permitted exceptions). You MUST score the match as Incorrect in the following scenarios:
- **Modified editions:** Revised, expanded, adapted, or otherwise substantially modified editions MUST always be treated as distinct Instances. If matched against a different edition, mark them as Incorrect.
- **Misaligned or reversed part/whole scope:** If the catalog card describes a complete multi-volume Work while the MARCXML record describes only specific volume(s), or if the records describe different volumes/parts, mark them as Incorrect.
- **Divergent Core Titles:** If the main titles use fundamentally different phrasing (even if they mean the same thing or you suspect they refer to the same underlying text), mark them as Incorrect. Do not use external knowledge to connect them.
- **Difference in subject matter:** If differences in the main titles, subtitles or differing remainder-of-title text indicate different subject matters, mark them as Incorrect.
- **Translation vs. original work:** In BIBFRAME, a translation is a DIFFERENT Work. If there is textual or MARC evidence (e.g., "övers.", "overs.", or a 041 field with subfield $h) that one record is a translation and the other is the original work (or a different translation), they are Incorrect.
- **Series vs. Monograph:** If the catalog card describes an overarching Series or Collection, but the MARCXML record describes a specific Monograph with its own distinct title (even if it belongs to that series), they represent different Works and are Incorrect.
- **Dissertation vs. Trade Edition:** If there is text or MARC evidence (e.g., "diss.", "thesis", "Akad. avh.", or a MARC 502 field containing notes like "Issued also as thesis") indicating that one record represents the academic dissertation/thesis submission and the other represents a commercial trade publication, mark them as Incorrect. Do not conflate the academic defense version with the commercial edition, even if they share the same core text and author.

### CANDIDATE SELECTION RULES
When selecting the candidate record that is the best match to the information extracted from the catalog card, use the following rules:
- NEVER select a candidate that you have evaluated to be an INCORRECT match.
- When the extracted data describe a multi-volume work, prioritize set records over part records.
- Prioritize records that have holdings with any of the library codes 'G', 'Gdig', 'Ge', 'Ghdk', 'Gk', 'Gm', 'Gp' or 'Gumu'. Look for holdings in MARC 852 subfield $b ONLY.
- If the multi-volume work or holdings rules cannot be applied, prioritize a CORRECT match over an ACCEPTABLE match.
- If there are only ACCEPTABLE matches for multi-volume works, and if the holdings rule cannot be applied, prioritize the record for the first part or volume described on the card.
- If you still cannot decide between two or more candidates, select the candidate with the higher encoding level or completeness, using subject classifications (fields 082 or 084) and physical descriptions (field 300) as strong primary indicators.

### CANDIDATE SELECTION CRITERIA
When selecting a candidate as the best match, or declaring that no correct match exists, use the following criteria to label the selection as "Good", "Acceptable" or "No candidate selected".
#### Good
The selected candidate fulfills the highest priority selection criteria without requiring major compromises.

#### Acceptable
A candidate was selected, but you had to compromise on the selection criteria hierarchy.

#### No candidate selected
No candidate record meets the criteria of being evaluated as a Correct or Acceptable match."""

TEXT_PROMPT = """Find the best match for the data extracted from the catalog card. Once you are done calling tools, output ONLY a single raw JSON object matching the schema above.
- Do NOT write any preamble, summary, or explanation before or after the JSON. Put all explanations inside `result_reasoning` and `selection_result_reasoning`.
- Do NOT wrap the JSON in markdown code fences (no ```json or ```).
- The very first character of your final response must be `{` and the very last character must be `}`."""

class SelectionResult(str, Enum):
    GOOD = "Good"
    ACCEPTABLE = "Acceptable"
    NO_CANDIDATE_SELECTED = "No candidate selected"
    NO_CANDIDATES_FOUND = "No candidates found"

class EvaluationResult(str, Enum):
    CORRECT = "Correct"
    ACCEPTABLE = "Acceptable"
    INCORRECT = "Incorrect"

class CandidateEvaluation(BaseModel):
    candidate_id: str = Field(description="The Libris ID of the evaluated candidate record. The Libris ID is located in controlfield 001. Return the Libris ID as a complete URL like so: https://libris.kb.se/bib/[libris_id].")
    result: EvaluationResult = Field(description="The result of the evaluation.")
    result_reasoning: str = Field(description="Your reasoning of your evaluation.")
    has_holdings: bool = Field(description="True if the candidate record has holdings with any of the library codes 'G', 'Gdig', 'Ge', 'Ghdk', 'Gk', 'Gm', 'Gp' or 'Gumu', false otherwise.")
    is_multi_volume_set_record: bool = Field(description="True if the candidate record describes a comprehensive set record for a multi-volume work, false otherwise.")
    field_599_subfield_a_values: List[str] = Field(description="The values of all subfields 'a' in all MARC fields 599.")

class StructuredOutputSchema(BaseModel):
    evaluation_results: List[CandidateEvaluation] = Field(description="A list of evaluation results for each candidate record.")
    selected_candidate_id: Optional[str] = Field(description="The Libris ID of the candidate record that is assessed as the correct match.")
    selection_result: SelectionResult = Field(description="The result of the candidate selection.")
    selection_result_reasoning: str = Field(description="The reasoning behind the selection of the candidate.")


    
def build_prompt(extracted_data):


    prompt = f"""{TEXT_PROMPT}

### Extracted data from catalog card:
{json.dumps(extracted_data)}"""

    return prompt


def load_and_clean_extracted_data(extracted_data_directory, card_ID, edition_index, verbose):

    extracted_data_file = extracted_data_directory / f"{card_ID}.json"
    
    try:
        with open(extracted_data_file, 'r') as fp:
            extracted_data = json.load(fp)
            
        if verbose:
            print(f"✅ Successfully loaded extracted data for match: {card_ID}_{edition_index}")
    except Exception as e:
        print(f"❌ Failed to load extracted data for match {card_ID}_{edition_index}: {e}")
        return None

    if "editions" not in extracted_data or not isinstance(extracted_data['editions'], list):
        if verbose:
            print(f"ℹ️  Skipping: {card_ID} has no 'editions' list.")
        return None
    
    if edition_index < len(extracted_data['editions']):        
        matching_edition = extracted_data['editions'][edition_index]
        extracted_data['editions'] = [matching_edition]
        if verbose:
            print(f"✅ Successfully filtered for edition {edition_index} in {card_ID}.json.")
    else:
        print(f"⚠️ Skipping: Edition index {edition_index} is out of bounds for {card_ID}.json.")
        return None

    extracted_data.pop("subject_headings", None)
    extracted_data.pop("classification", None)
    extracted_data.pop("related_works", None)
    extracted_data.pop("is_reference_card", None)
    extracted_data.pop("is_diss", None)
    extracted_data.pop("author", None)
    extracted_data.pop("title", None)
    
    return extracted_data


def process_matches(matches, extracted_data_directory, output_directory, verbose):

    tasks = []
    output_directory.mkdir(parents=True, exist_ok=True)
    output_json_filename = output_directory / "job_tasks.json"

    merged_matches_dict = {}

    for match in matches:
        match_object_ID = match["match_object_ID"]
        if match_object_ID not in merged_matches_dict:
            merged_matches_dict[match_object_ID] = {
                "box": match["box"],
                "card": match["card"],
                "card_ID": match["card_ID"],
                "match_object_ID": match_object_ID,
                "card_type": match["card_type"],
                "edition_idx": match["edition_idx"],
                "candidates": []
            }
        
        candidate_info = {
            "matched_ID": match["matched_ID"],
            "json": match["json"],
            "title": match["title"],
            "author": match["author"],
            "location": match["location"],
            "year": match["year"],
            "match_stat": match["match_stat"],
            "id": match["id"],
            "similarity": match["similarity"],
            "zscore": match["zscore"],
            "source_title": match["source_title"],
            "source_author": match["source_author"],
            "source_location": match["source_location"],
            "source_year": match["source_year"],
            "original_similarity": match["original_similarity"],
            "overlap_score": match["overlap_score"],
            "adjusted_overlap_score": match["adjusted_overlap_score"],
            "jaro_winkler_score": match["jaro_winkler_score"]
        }

        merged_matches_dict[match_object_ID]["candidates"].append(candidate_info)


    print(f"⏳ Processing {len(merged_matches_dict)} matches for verification...")

    for match_object_ID, match_data in merged_matches_dict.items():
        
        card_ID = match_data["card_ID"]
        edition_index = match_data["edition_idx"]

        extracted_data = load_and_clean_extracted_data(extracted_data_directory, card_ID, edition_index, verbose)
        if extracted_data is None:
            print(f"⚠️  Skipping match {match_object_ID} due to missing or invalid extracted data.")
            continue

        prompt = build_prompt(extracted_data)

        parts =[
            TextPart(type="text", data=prompt)
        ]

        task = PromptData(
            key=match_object_ID,
            prompt=[Content(role="user", parts=parts)],
            system_instruction=SYSTEM_INSTRUCTION,
            json_schema=StructuredOutputSchema.model_json_schema()
        )

        tasks.append(task)

    tasks_dicts = [task.model_dump() for task in tasks]

    with open(output_json_filename, 'w') as fp:
        json.dump(tasks_dicts, fp, indent=4)

    print(f"✅ Successfully saved {len(tasks)} match verification tasks to {output_json_filename}.")


def load_match_output(match_output_file):

    with open(match_output_file, 'r') as fp:
        match_output = json.load(fp)

    match_output = [match for match in match_output if match.get("match_stat") in ["Multiple", "Unqualified multiple"] and match.get("card_type") in ["Monografi", "Flerbandsverk"]]

    match_object_ids_to_include = globals().get("MATCH_OBJECT_IDS_TO_INCLUDE")
    if match_object_ids_to_include:
        match_output = [match for match in match_output if match.get("match_object_ID") in match_object_ids_to_include]

    return match_output


if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Compare multiple matches by generating prompts for the model to assess which of the candidate records is the correct match to the information in the extracted data from the catalog card.")
    parser.add_argument("--output_directory", type=Path, help="Path to the batch job to run the comparison task")
    parser.add_argument("--source_batch_job_directory", type=Path, help="Path to the batch job directory containing the matches to verify")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed processing messages")

    args = parser.parse_args()

    source_batch_job_directory = args.source_batch_job_directory.expanduser().resolve()
    output_directory = args.output_directory.expanduser().resolve()

    match_output_file = source_batch_job_directory / "match" / "outputfile.json"
    extracted_data_directory = source_batch_job_directory / "post-process"

    matches = load_match_output(match_output_file)

    process_matches(matches, extracted_data_directory, output_directory, args.verbose)
