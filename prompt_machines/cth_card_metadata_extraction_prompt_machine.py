from pathlib import Path
import argparse
import json
import base64
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum
from kortkat.prompt_data import PromptData, Content, TextPart, InlineDataPart

MODULE_DIR = Path(__file__).resolve().parent

SYSTEM_INSTRUCTION = ""

TEXT_PROMPT = "This is a scanned type written library catalog card with handwritten notes. Extract the fields present."

class IpacCatalogCard(BaseModel):
    """Field descriptions hold the exact prompt wording tested against the VLM, including notations (spaces etc.) — they are
    injected into the extraction prompt verbatim (see field_instructions), so any rewording
    changes model behavior and should be re-verified against a few sample cards."""

    heading: Optional[str] = Field(None, description=(
        ' - the first line in the top left corner, usually underlined with a straight or dotted handwritten line, '
        'often an author name, a title or a subject word. Always return it here, '
        'even if the same text is also returned as authors or title (then return it in both fields). '
        'Include commas, dots and a leading "+" as is, but only the underlined part. If there is no such line, return null'
    ))
    authors: List[str] = Field(default_factory=list, description=(
        ' (surnames are often underlined and sometimes following the first name, "/" is often used '
        'to mark calling name, / should be removed in response), include commas and dots as is, '
        'multiple authors are usually separated with "&" or "and" or "och", return multiple as a list'
    ))
    editors: List[str] = Field(default_factory=list, description=(
        ' (usually preceded by "ed" or "ed." or "red." or "Ed. by"or "redaktör" or "editor") and in the form "firstname lastname" '
        ' Can be located after the title, i.e. "title / ed. by editorname" or "title. Ed. by editorname" or "title / red. editorname" or "title. Redaktör editorname", '
        'If not possible to determine first and last name, return as is) '
    ))
    title: Optional[str] = Field(None, description=(
        ' - usually the line below authors, should never start with "=" (then it is a series title instead), '
        'include commas and dots as is'
    ))
    language: Optional[str] = Field(None, description=(
        ' - if possible try and determine the language of title, return as iso-639-2 code [eg. "eng" for '
        'English, "swe" for Swedish, "ger" for German], otherwise return null'
    ))
    place_of_publication: Optional[str] = Field(None, description=(
        ', sometimes handwritten within square brackets, e.g. "[Stockholm]" or "[Uppsala]" '
    ))
    year_of_publication: Optional[str] = Field(None, description=(
        ' - if possible, return as a 4-digit year (string), otherwise return as is (e.g. "1950-")'
    ))
    extent: Optional[str] = Field(None, description=(
        ' - number of pages, (often preceded or followed by "s." or "sidor" or or "s" or "p" or "pp")'
    ))
    edition: Optional[str] = Field(None, description=(
        ' - usually numeric and followed by "uppl." or "uppl" or "upplaga" or "edition" or "ed." or "ed" or "utgåva" or "utg"'
        'Do not confuse with "Ed. by" or "edited " which indicates an Editor and should be returned as Editors, not an edition., '
        ' If edition is not found, return null'
    ))
    format: List[str] = Field(default_factory=list, description=(
        ' - Example of formats are ["Br.", "Br", "(Br)", "(Br.)", "4:o", "8:o", "12:o", "Fol"], '
        'often handwritten'
    ))
    shelf: Optional[str] = Field(None, description=(
        ' (often in the form of a handwritten square root symbol followed by digits, e.g. '
        '"√" + "2023", sometimes preceded by a handwritten abbreviation, e.g. "Br." or "hylla" or "Fol.") that should be included in response '
        'or a square root symbol that should be replaced with "V" in response. Can also be a handwritten note in the lower right part of the card, consisting of an acronym followed by digits i.e. "TA 123". ' \
        'This can also be follwed by square brackets, i.e. "[Stockholm]" that should be included in response. '
        'Can also be a similair code in the top right corner that does not start with "+", e.g. "VM 745" (a top right code starting with "+" is classification_code). '
        'It does not always have a leading square root symbol or contain digits, i.e. can be "Q". '
        'The whole string should be returned as is, including any abbreviations - like "Br." - and spaces or square brackets. '
        'If shelf not found, return classification_code as shelf if present. If shelf or classification_code not found on the card, return null.'
    ))
    classification_code: Optional[str] = Field(None, description=(
        ' (only in the top right corner, never the heading, normally hand written, usually in the format letters and '
        'numbers, i.e. "+QC 21", almost always preceded by "+" that should not be included in response, '
        'sometimes preceeded by a handwritten abbreviation [e.g. "br] that should not be included in response; '
        'a code in the top right corner without a leading "+" is shelf, not classification_code)'
    ))
    items: List[str] = Field(default_factory=list, description=(
        ' (repeatable, usually located in the bottom left corner or centered, normally notated accession '
        'numbers [short year + number, e.g. "53.123"]), sometimes preceded by an abbreviation, e.g. "Sv.", '
        'that should be included in response, usually typed, remove any trailing dots "." from items in response, '
        'only accession numbers containing digits, never the bottom_note acronym [e.g. "IJ" or "kh"])'
    ))
    source_publication: Optional[str] = Field(None, description=' (usually preceded by "in:" or "i:" or "ur:")')
    series: Optional[str] = Field(None, description=(
        ' - often preceded by "=" or "serie" (should not be included in response), can be enclosed in '
        'slashes ("/") or parentheses, eg. "=Paper. ...." or "serie: Papers - ....", please include the '
        'full string after "=" or "serie" in response (can include multiple "." and also information such as "Bd" or "Bd" or "Vol" or "Vol." followed by numbers, e.g. "Bd 1-2" when adjacent to the series title, even on a new line), '
    ))
    reference: Optional[str] = Field(None, description=' (usually preceded by (case insensitive) "se:" or "se " or "Se;" or "hänvis" or "ref:" or "I:". Author name(s) or subject on top left is usually preceeded by "+")')
    notes: Optional[str] = None
    bottom_note: Optional[str] = Field(None, description=' (bottom center, usually an acronym, e.g. ["vb" or "kh"])')
    systematic_card: bool = Field(False, description=(
        ', true or false, return true if the card only consists of a single call number and description or keywords, and no title or author/editor etc., ' \
        'usually in the top right corner, '
        '(otherwise return false)'
    ))
    reference_card: bool = Field(False, description=(
        ', true or false, return true if reference has a value or if the heading is preceded by "+", otherwise return false'
    ))
    offprint_card: bool = Field(False, description=(
            ', true or false, return true if the card describes an offprint (source usually indicated by "Ur:" or "ur:" '
            'followed by a source_publication), otherwise return false'
    ))
    article_reference_card: bool = Field(False, description=(
        ', true or false, return true if the card is a reference to an article (usually indicated by "i:" or "in:" '
        'followed by a journal name and sometimes a volume/issue/year), otherwise return false'
    ))
    serial_publication_card: bool = Field(False, description=(
        ', true or false, usually indicated by year_of_publication being a range (e.g. "1950-") or multiple '
        'years (e.g. "1990, 1992, 1995"), often has information about volume ("vol." or "Vol.")'
    ))
    multipart_work_card: bool = Field(False, description=(
        ', true or false, return true if the card is describing a multipart work, usually identified with "Bd" or '
        'Band" or "bd." or "Bd" followed by numbers, eg "Bd 1-2" when adjacent to the title (only), '
        'Often the card will have multiple parts listed on separate lines, i.e. "1 (1926)", "2 (1930)", "3 (abcd)" etc. and also multiple items,'
        'otherwise return false'
    ))
    monograph_card: bool = Field(False, description=(
        ', true or false, return true if all the previous are false (multipart_work_card excluded, could be true in this case) and the card has a title and author/editor, otherwise return false. Return 0 if the card is a reference card, serial publication card, or multipart work card'
    ))
    uncertain_fields: List[str] = Field(default_factory=list, description=(
        ' (list the names of every field above, exactly as written above, whose value you could not read with '
        'certainty: e.g. smudged, faint, partly hidden, ambiguous handwriting, or a value you had to guess. '
        'Check each field you filled in; an empty list means you are certain of every value, '
        'e.g. ["shelf", "items"])'
    ))
    handwritten_fields: List[str] = Field(default_factory=list, description=(
        ' (list the names of every field above, exactly as written above, whose value is handwritten on the card '
        'rather than typed, e.g. ["shelf", "classification_code"])'
    ))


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
            json_schema=IpacCatalogCard.model_json_schema()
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
       print(f"Added {total_images} images tasks file: {output_json_filename}")
  

if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Process images in a directory.")
    parser.add_argument("--source_image_directory", type=Path, help="Path to the image directory")
    parser.add_argument("--output_directory", type=Path, help="Path to where to put the json output")
    parser.add_argument("--start_index", type=int, default=0, help="Starting index of images to process")
    parser.add_argument("--end_index", type=int, default=-1, help="Ending index of images to process (-1 for all)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed processing messages")

    args = parser.parse_args()

    process_directory(args.source_image_directory, args.output_directory, args.start_index, args.end_index, args.verbose)