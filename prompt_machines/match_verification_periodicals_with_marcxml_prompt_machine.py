from pathlib import Path
import argparse
import json
from numpy.random import sample
import pandas as pd
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum
from kortkat.prompt_data import PromptData, Content, TextPart
from elasticsearch import Elasticsearch
import io
import pymarc

# Filter by specific match_object_IDs for testing purposes. If you want to process all matches, set this variable to None or an empty list.
# Batch 1
#MATCH_OBJECT_IDS_TO_INCLUDE = ["001_00015_0", "001_00051_0", "001_00054_0", "001_00083_0", "001_00122_0", "001_00146_0", "010_00023_0", "010_00027_0", "010_00036_0", "010_00104_0", "010_00125_0", "010_00141_1", "010_00167_0", "010_00298_0", "010_00312_0", "010_00320_0", "010_00334_0", "010_00369_0", "010_00375_0", "010_00387_1", "010_00476_0", "010_00477_0", "010_00486_0", "010_00504_0", "010_00541_0", "010_00542_0", "010_00552_2", "010_00668_0", "010_00675_0", "011_00025_0", "011_00029_0", "011_00069_0", "011_00094_0", "011_00097_0", "011_00156_0", "011_00157_0", "011_00158_0", "011_00160_0", "011_00162_0", "011_00178_0", "011_00224_0", "011_00228_0", "011_00232_0", "011_00238_0", "011_00240_0", "011_00270_0", "011_00387_0", "011_00397_1", "011_00409_0", "011_00455_0", "011_00492_0", "011_00511_0", "011_00523_0", "011_00525_0", "011_00527_0", "011_00530_0", "011_00559_0", "011_00560_0", "011_00568_0", "011_00577_1", "011_00593_0", "011_00601_0", "011_00603_0", "011_00622_1", "011_00632_0", "011_00633_0", "011_00640_0", "011_00656_0", "012_00017_0", "012_00191_0", "012_00200_0", "012_00203_0", "012_00246_0", "012_00299_0", "012_00300_0", "012_00311_0", "012_00313_0", "012_00319_0", "012_00338_0", "012_00359_0", "012_00386_0", "012_00400_0", "012_00408_0", "012_00409_0", "012_00410_0", "012_00465_0", "012_00481_0", "012_00512_0", "012_00541_0", "012_00544_0", "012_00594_0", "012_00598_0", "012_00599_0", "012_00621_0", "012_00626_0", "012_00650_0", "012_00676_0", "012_00680_0", "012_00719_0", "013_00011_0", "013_00032_0", "013_00070_0", "013_00072_0", "013_00087_0", "013_00120_1", "013_00170_2", "013_00183_0", "013_00184_0", "013_00204_0", "013_00215_0", "013_00233_0", "013_00270_0", "013_00282_0", "013_00292_0", "013_00366_0", "013_00378_0", "013_00381_0", "013_00486_0", "013_00497_0", "013_00540_0", "013_00551_0", "013_00551_1", "013_00554_0", "013_00564_0", "013_00607_0", "013_00615_0", "013_00617_0", "014_00043_0", "014_00053_0", "014_00069_0", "014_00083_0", "014_00096_2", "014_00097_0", "014_00106_0", "014_00139_0", "014_00158_0", "014_00159_0", "014_00185_0", "014_00187_0", "014_00204_0", "014_00226_1", "014_00248_0", "014_00316_0", "014_00352_0", "014_00359_0", "014_00365_0", "014_00396_0", "014_00409_0", "014_00469_0", "014_00520_0", "014_00566_0", "014_00607_0", "014_00635_0", "014_00769_0", "014_00771_0", "015_00051_0", "015_00058_0", "015_00060_0", "015_00071_0", "015_00126_0", "015_00177_0", "015_00196_1", "015_00209_0", "015_00210_0", "015_00234_0", "015_00235_1", "015_00244_1", "015_00260_0", "015_00260_3", "015_00265_0", "015_00271_0", "015_00276_0", "015_00277_1", "015_00297_1", "015_00341_0", "015_00350_0", "015_00363_0", "015_00380_0", "015_00485_0", "015_00526_0", "015_00533_3", "015_00549_0", "015_00567_2", "015_00568_0", "015_00570_0", "015_00572_1", "015_00575_0", "015_00578_0", "015_00579_0", "017_00134_1", "017_00264_0", "017_00265_1", "017_00299_0", "017_00328_0", "017_00344_0", "017_00364_0", "017_00376_0", "017_00378_0", "017_00421_0", "017_00427_0", "017_00429_0", "017_00435_0", "017_00455_0", "017_00462_0", "017_00462_1", "017_00463_0", "017_00463_1", "017_00465_0", "017_00465_1", "017_00518_1", "017_00522_0", "017_00524_0", "017_00527_0", "017_00543_0", "017_00546_0", "017_00548_0", "017_00554_0", "017_00584_0", "017_00596_0", "017_00625_0", "017_00637_0", "017_00646_0", "017_00666_1", "017_00668_0", "017_00686_0", "018_00001_0", "018_00021_0", "018_00050_0", "018_00056_0", "018_00058_0", "018_00070_0", "018_00074_0", "018_00114_0", "018_00118_1", "018_00155_0", "018_00182_0", "018_00194_0"]

# Batch 2
#MATCH_OBJECT_IDS_TO_INCLUDE = ["021_00064_0", "021_00104_0", "021_00118_0", "021_00121_0", "021_00121_1", "021_00157_0", "021_00201_0", "021_00203_0", "021_00205_0", "021_00247_0", "021_00248_0", "021_00270_0", "021_00285_0", "021_00362_0", "021_00404_0", "021_00414_0", "021_00456_0", "021_00495_0", "021_00497_0", "021_00502_0", "021_00540_0", "021_00619_0", "021_00663_0", "021_00673_0", "021_00710_0", "021_00735_1", "022_00009_0", "022_00104_0", "022_00128_0", "022_00131_0", "022_00135_0", "022_00141_0", "022_00176_2", "022_00176_3", "022_00217_0", "022_00250_0", "022_00256_0", "022_00352_0", "022_00352_1", "022_00370_0", "022_00372_0", "022_00374_0", "022_00395_0", "022_00458_0", "022_00487_0", "022_00488_0", "022_00489_0", "022_00599_0", "022_00605_0", "022_00633_0", "022_00641_0", "022_00643_0", "022_00658_0", "022_00669_0", "023_00022_0", "023_00022_1", "023_00036_0", "023_00066_0", "023_00114_0", "023_00147_0", "023_00175_0", "023_00181_0", "023_00190_0", "023_00193_0", "023_00204_0", "023_00228_0", "023_00353_0", "023_00376_0", "023_00378_0", "023_00403_0", "023_00417_0", "023_00424_0", "023_00521_0", "023_00543_0", "023_00544_0", "023_00548_0", "023_00611_0", "023_00611_1", "023_00617_0", "023_00631_0", "023_00639_0", "023_00640_0", "023_00659_0", "023_00666_0", "023_00730_0", "024_00008_0", "024_00028_0", "024_00042_0", "024_00052_0", "024_00073_0", "024_00094_0", "024_00120_0", "024_00145_0", "024_00162_0", "024_00162_2", "024_00162_3", "024_00170_0", "024_00235_0", "024_00257_0", "024_00266_0", "024_00276_0", "024_00276_1", "024_00277_0", "024_00278_0", "024_00280_0", "024_00281_0", "024_00284_2", "024_00296_0", "024_00337_0", "024_00339_0", "024_00364_0", "024_00365_0", "024_00438_0", "024_00493_0", "024_00528_0", "024_00562_0", "024_00566_0", "024_00575_2", "024_00612_0", "024_00620_0", "024_00627_0", "024_00629_0", "024_00630_0", "024_00683_0", "024_00692_0", "024_00693_0", "024_00708_0", "024_00710_0", "025_00071_0", "025_00093_0", "025_00096_0", "025_00102_0", "025_00120_0", "025_00121_0", "025_00154_0", "025_00224_0", "025_00241_0", "025_00263_0", "025_00282_0", "025_00311_0", "025_00343_0", "025_00445_0", "025_00539_0", "025_00541_0", "025_00550_1", "025_00556_0", "025_00575_0", "026_00023_0", "026_00059_0", "026_00090_0", "026_00105_0", "026_00142_0", "026_00144_0", "026_00173_0", "026_00222_0", "026_00424_0", "026_00427_0", "026_00429_0", "026_00438_0", "026_00488_0", "026_00502_0", "026_00506_0", "026_00510_0", "026_00530_0", "026_00535_0", "026_00551_0", "026_00556_0", "026_00569_1", "026_00662_0", "026_00696_0", "026_00701_0", "030_00630_1", "030_00631_0", "030_00632_1", "030_00632_2", "030_00634_0", "030_00642_2", "030_00645_0", "030_00646_0", "030_00658_0", "030_00660_1", "030_00665_0", "030_00666_1", "030_00674_0", "030_00701_0", "030_00734_0", "031_00007_0", "031_00009_0", "031_00080_0", "031_00092_0", "031_00092_1", "031_00095_0", "031_00136_0", "031_00143_0", "031_00181_1", "031_00241_0", "031_00268_0", "031_00302_0", "031_00309_0", "031_00310_0", "031_00346_0", "031_00366_0", "031_00450_0", "031_00467_0", "031_00622_0", "031_00659_0", "031_00698_0", "032_00020_0", "032_00075_0", "032_00104_0", "032_00136_0", "032_00152_0", "032_00180_0", "032_00248_0", "032_00312_0", "032_00320_0", "032_00334_0", "032_00336_0", "032_00382_0", "032_00413_0", "032_00414_0", "032_00416_0", "032_00422_0", "032_00422_1", "032_00423_0", "032_00472_0", "032_00481_0", "032_00494_0"]

es = Elasticsearch("http://localhost:9200")
INDEX_NAME = "records"

SYSTEM_INSTRUCTION = """### ROLE
You are an expert librarian and archivist. Your task is to assess whether the record extracted from a catalog card matches the information in the MARCXML record.

### Overall instructions
- **Strict Evidence-Based Evaluation:** Base your assessment solely on the provided text. Do not invent context or make assumptions about cataloger intent. Do not use your pre-trained external knowledge to bridge gaps between records. If a connection requires knowledge not explicitly stated in the provided fields, you must treat them as different Works.
- **BIBFRAME 2.0 as a reference:** You are evaluating matches at the Work and Instance levels according to the BIBFRAME 2.0 model. A Work represents the conceptual essence of the cataloged resource (the core title, authorship, and language). An Instance represents a specific physical or digital embodiment of a Work (e.g., a specific edition published by a specific publisher in a specific year and place).
- **Evaluating Language:** The extracted iso_language_code and iso_language_name are AI-generated and frequently incorrect (e.g., guessing Latin when the text is Greek, or Swedish when the text is Sami). The MARCXML record can also contain incorrect language codes caused by cataloging mistakes. Do not fail a match based solely on the language codes. To determine if the language actually differs, you must look for concrete textual evidence (title wording, statement of responsibility).
- **Danish/Norwegian Overlap:** Historically, written Danish and Norwegian (Riksmål) were nearly identical. Treat discrepancies between Danish and Norwegian language codes as matching Works if the title, author, and year match.
- **Authorship Flexibility:** The extraction tool may occasionally put the subject of a biography, an editor, or a compiler into the main_author field. Always cross-reference the extracted author with the MARCXML 700 fields (added entries) and the title string. If the person exists in both records in any capacity, do not fail the match on authorship alone.

### ASSESSMENT CATEGORIES
#### Correct
It should be obvious that the catalog card and the MARCXML record describe the same Instance according to BIBFRAME 2.0. The physical details align.

#### Acceptable
It should be obvious that the catalog card and the MARCXML record describe the same Work according to BIBFRAME 2.0, even if they represent different Instances.
Note: A valid part/whole relationship is allowed ONLY if one record describes a multi-volume Work and the other describes a specific volume or page range of that exact same Work. It does NOT apply to translations or series.

You MUST tolerate the following Instance discrepancies:
- **Varying length and specificity of the title:** The core title must align, but you must tolerate missing subtitles, differing remainder-of-title text, dropped descriptive elements, or the use of legacy bracketed summaries (e.g., [M.fl. uppsatser...]).

#### Incorrect
The catalog card and the MARCXML record do NOT describe the same Work or Instance according to BIBFRAME 2.0. You MUST score the match as Incorrect in the following scenarios:
- **Divergent Core Titles:** If the main titles use fundamentally different phrasing (even if they mean the same thing or you suspect they refer to the same underlying text), mark them as Incorrect. Do not use external knowledge to connect them.
- **Difference in subject matter:** If differences in the main titles, subtitles or differing remainder-of-title text indicate different subject matters, mark them as Incorrect.
- **Translation vs. original work:** In BIBFRAME, a translation is a DIFFERENT Work. If there is textual or MARC evidence (e.g., "övers.", "overs.", or a 041 field with subfield $h) that one record is a translation and the other is the original work (or a different translation), they are Incorrect.
- **Series vs. Monograph:** If the catalog card describes an overarching Series or Collection, but the MARCXML record describes a specific Monograph with its own distinct title (even if it belongs to that series), they represent different Works and are Incorrect."""

TEXT_PROMPT = """Apply the BIBFRAME 2.0 assessment criteria to evaluate the following candidate match. 

First, provide a brief reasoning step verifying the core Work (title, authorship, language) and explicitly noting any tolerated Instance variances (e.g., publisher, place, subtitle length).
Second, output your final verdict as exactly one of the following: [Correct, Acceptable, Incorrect]."""

class Result(str, Enum):
    CORRECT = "Correct"
    ACCEPTABLE = "Acceptable"
    INCORRECT = "Incorrect"

class StructuredOutputSchema(BaseModel):
    reasoning: Optional[str] = Field(description="Your brief explanation to the result.")
    result: Result = Field(description="The result of the assessment.")

def build_prompt(extracted_data, marcxml_record):
    prompt = f"""{TEXT_PROMPT}

### Extracted data from catalog card:
{json.dumps(extracted_data)}

### MARCXML record:
{marcxml_record}"""

    return prompt

def load_marcxml_data(libris_ID, verbose):

    query = {
        "query": {
            "bool": {
                "filter": [
                    {
                        "term": {
                            "id.keyword": libris_ID
                        }
                    }
                ]
            }
        }
    }

    try:
        response = es.search(index=INDEX_NAME, **query)

        hits = response.get("hits", {}).get("hits", [])
        if hits:
            marcxml = hits[0]["_source"].get("marcxml")

            if not marcxml:
                print(f"⚠️  No MARCXML data found for ID: {libris_ID}")
                return None

            if verbose:
                print(f"✅ Successfully loaded MARCXML data for ID: {libris_ID}")
            
            marcxml_bytes = io.BytesIO(marcxml.encode('utf-8'))
            records = pymarc.parse_xml_to_array(marcxml_bytes)

            if not records:
                print(f"⚠️  No MARCXML records found for ID: {libris_ID}")
                return None

            record = records[0]

            tags_to_remove = ['887']
            fields_to_remove = record.get_fields(*tags_to_remove)
            for field in fields_to_remove:
                record.remove_field(field)

            for field in list(record.fields):
                if not field.is_control_field():
                    if field.get_subfields('5'):
                        record.remove_field(field)

            modified_xml_bytes = pymarc.record_to_xml(record)
            modified_xml_string = modified_xml_bytes.decode('utf-8')
            
            return modified_xml_string
            
        else:
            print(f"⚠️  No MARCXML data found for ID: {libris_ID}")
            return None
        
    except Exception as e:
        print(f"❌ Failed to retrieve MARCXML data for ID: {libris_ID}. Error: {e}")
        return None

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

    keys_to_remove = [
        "subject_headings", "classification", "related_works", 
        "is_reference_card", "is_diss", "author", "title"
    ]
    for key in keys_to_remove:
        extracted_data.pop(key, None)

    return extracted_data


def process_matches(matches, extracted_data_directory, output_directory, verbose):

    tasks = []
    output_directory.mkdir(parents=True, exist_ok=True)
    output_json_filename = output_directory / "job_tasks.json"

    print(f"⏳ Processing {len(matches)} matches for verification...")

    for match in matches:
        
        match_object_ID = match["match_object_ID"]
        card_ID = match["card_ID"]
        edition_index = match["edition_idx"]

        extracted_data = load_and_clean_extracted_data(extracted_data_directory, card_ID, edition_index, verbose)
        if extracted_data is None:
            print(f"⚠️  Skipping match {match_object_ID} due to missing or invalid extracted data.")
            continue

        marcxml = load_marcxml_data(match["id"], verbose)
        if marcxml is None:
            print(f"⚠️  Skipping match {match_object_ID} due to missing MARCXML data.")
            continue

        prompt = build_prompt(extracted_data, marcxml)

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

    match_output = [match for match in match_output if match.get("match_stat") in ["Single", "Unqualified"] and match.get("card_type") in ["Seriell resurs"]]

    match_object_ids_to_include = globals().get("MATCH_OBJECT_IDS_TO_INCLUDE")
    if match_object_ids_to_include:
        match_output = [match for match in match_output if match.get("match_object_ID") in match_object_ids_to_include]

    return match_output


if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Verify the matches by generating prompts for the model to assess whether the information in the extracted data from the catalog card matches the information in the record at the provided URL.")
    parser.add_argument("--output_directory", type=Path, help="Path to the batch job to run the verification task")
    parser.add_argument("--source_batch_job_directory", type=Path, help="Path to the batch job directory containing the matches to verify")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed processing messages")

    args = parser.parse_args()

    source_batch_job_directory = args.source_batch_job_directory.expanduser().resolve()
    output_directory = args.output_directory.expanduser().resolve()

    match_output_file = source_batch_job_directory / "match" / "outputfile.json"
    extracted_data_directory = source_batch_job_directory / "post-process"

    matches = load_match_output(match_output_file)

    process_matches(matches, extracted_data_directory, output_directory, args.verbose)