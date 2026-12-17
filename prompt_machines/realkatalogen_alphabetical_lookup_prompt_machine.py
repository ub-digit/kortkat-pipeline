from pathlib import Path
import argparse
import json
import base64
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum
from kortkat.prompt_data import PromptData, Content, TextPart, InlineDataPart

MODULE_DIR = Path(__file__).resolve().parent


SYSTEM_INSTRUCTION = """### ROLE AND TASK
You are an expert librarian and archivist. Your task is to identify and locate the corresponding card in the alphabetical catalog or declare that no match exists.

### WORKFLOW
1. **Read the card carefully:** Extract the author/creator (if present), core title words, publication place, and publication year. Ignore the subject heading or classification code at the top when building your search query, as those do not appear on the alphabetical card.
2. **Search (`search_cards`):** Start with a focused query using the author surname, 2–4 distinctive title words, and the year (if present).
   - If the first search misses, broaden your query (drop the year, use fewer title words, or try spelling variants for older Swedish/foreign orthography).
   - Run at most 3 `search_cards` calls.
3. **Follow cross-references (`Se:`):** If a promising hit is a cross-reference card (e.g., `Se: [Author, Name]`), run one follow-up `search_cards` call using the referenced name or title to find the main entry.
4. **Check adjacent cards (`get_neighbor_cards`):** If you find the right author or a related card in a `box`, but the exact work is missing, cut off, or appears to be a continuation card (often marked with a dash `—` instead of repeating the author's name), call `get_neighbor_cards` on that `box` and `sequencenum` before giving up.
5. **Stop and decide:** Do not exceed 4 total tool calls. If no card clearly matches the same bibliographic item, stop searching and report that no match was found.

### MATCHING RULES
- **Strict evidence-based matching:** Base your decision solely on the card image and the returned `ocr_text`. Do not invent connections or assume a match if the title, author, or edition clearly diverge.
- **Tolerate OCR noise and abbreviations:** Expect historical OCR typos (e.g., `f`/`s`, `ä`/`a`, broken words) and catalog abbreviations (e.g., `8:o`, `Sthlm`, `Gbg`, `m.fl.`).
- **Distinguish match confidence:**
  - `"Match"`: The `ocr_text` clearly describes the same publication/edition as the subject card.
  - `"Possible match"`: Strong overlap in author and title, but OCR noise, truncation, or minor edition differences leave some uncertainty.
  - `"No match"`: Candidates were inspected, but none match the subject card.
  - `"No candidates found"`: Searches returned no plausible candidates at all."""

TEXT_PROMPT = """Locate the corresponding card in the alphabetical catalog. Once you are done calling tools, output ONLY a single raw JSON object matching the schema above.
- Do NOT write any preamble, summary, or explanation before or after the JSON. Put all explanations inside `reasoning`.
- Do NOT wrap the JSON in markdown code fences (no ```json or ```).
- The very first character of your final response must be `{` and the very last character must be `}`."""


class MatchStatus(str, Enum):
    MATCH = "Match"
    POSSIBLE_MATCH = "Possible match"
    NO_MATCH = "No match"
    NO_CANDIDATES_FOUND = "No candidates found"


class ExtractedFromSubjectCard(BaseModel):
    subject_heading: Optional[str]
    author: Optional[str]
    title: Optional[str]
    year: Optional[str]
    place: Optional[str]


class StructuredOutputSchema(BaseModel):
    extracted_from_subject_card: ExtractedFromSubjectCard = Field(
        description="Key bibliographic details read from the uploaded subject-catalog card image."
    )
    matched_card_id: Optional[str] = Field(
        description="The `card_id` of the matching alphabetical card (e.g., '001_00012'), or null if no match was found."
    )
    match_status: MatchStatus
    alternative_card_ids: List[str] = Field(
        description="Up to 3 other plausible `card_id` values (e.g., a `Se:` cross-reference or related edition), or an empty array []."
    )
    reasoning: str = Field(
        description="Concise explanation of why the card matched (noting any OCR typos or cross-references followed) or why no match was found."
    )
    


def process_directory(input_directory, output_directory, start_index, end_index, verbose):
    total_images = 0

    output_directory.mkdir(parents=True, exist_ok=True)

    image_files = [f for f in sorted(input_directory.glob('*.jpg'))]

    if start_index != 0:
        start_index -= 1

    if end_index == -1:
        end_index = len(image_files)

    output_json_filename = output_directory / "job_tasks.json"

    tasks = []

    for i in range(start_index, end_index):
        image_file = image_files[i]
        with open(image_file, "rb") as image:            
            base64_string = base64.b64encode(image.read()).decode("utf-8")
        
        parts =[
            InlineDataPart(type="inlineData", mimeType="image/jpeg", data=base64_string),
            TextPart(type="text", data=TEXT_PROMPT)
        ]

        task = PromptData(
            key=image_file.stem,
            prompt=[Content(role="user", parts=parts)],
            system_instruction=SYSTEM_INSTRUCTION,
            json_schema=StructuredOutputSchema.model_json_schema()
        )

        tasks.append(task)
        
        total_images += 1
        if verbose:
            print(f"Added image {image_files[i]} successfully.")

    tasks_dicts = [task.model_dump() for task in tasks]

    with open(output_json_filename, 'w') as fp:
        json.dump(tasks_dicts, fp, indent=4)

    if total_images == 0:
       print("No images were processed. Please check the input directory and parameters.")
       exit(1)
    else:
       print(f"Added {total_images} tasks to: {output_json_filename}")
  

if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Process images in a directory.")
    parser.add_argument("--source_image_directory", type=Path, help="Path to the image directory")
    parser.add_argument("--output_directory", type=Path, help="Path to where to put the json output")
    parser.add_argument("--start_index", type=int, default=0, help="Starting index of images to process")
    parser.add_argument("--end_index", type=int, default=-1, help="Ending index of images to process (-1 for all)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed processing messages")

    args = parser.parse_args()

    process_directory(args.source_image_directory, args.output_directory, args.start_index, args.end_index, args.verbose)