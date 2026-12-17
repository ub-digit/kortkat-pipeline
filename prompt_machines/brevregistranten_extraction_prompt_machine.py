from pathlib import Path
import argparse
import json
import base64
from typing import Optional, List
from pydantic import BaseModel, Field
from kortkat.prompt_data import PromptData, Content, TextPart, InlineDataPart

SYSTEM_INSTRUCTION = "You are an archivist who is an expert in extracting information from images of index cards. The cards are part of a correspondent index and contain information about letters, such as the sender, recipient, number of letters, years, and other relevant details. Your task is to analyze the image of the index card and extract as much information as possible to fill in the fields of the provided JSON schema."
TEXT_PROMPT = "Extract the information from the index card."

MODULE_DIR = Path(__file__).resolve().parent
DATA_DIR = MODULE_DIR / "brevregistranten_extraction_data"


class Person(BaseModel):
    name: str = Field(description="The name of the person.")
    year_of_birth: Optional[int] = Field(description="The year of birth of the person, if available. Year of birth is often indicated by the term 'f.' followed by the year (e.g., 'f. 1850').")
    year_of_death: Optional[int] = Field(description="The year of death of the person, if available. Year of death is often indicated by the term 'd.' followed by the year (e.g., 'd. 1920').")    
    profession_and_location: Optional[str] = Field(description="The profession, academic title, or role of the person, along with any associated location (e.g., 'docent Uppsala'). This field may contain both the profession and location in a single string, as they are often written together on the card.")

class StructuredOutputSchema(BaseModel):
    sender: Optional[Person] = Field(description="The sender of the letters.")
    recipient: Optional[Person] = Field(description="The recipient of the letters.")
    letter_count: Optional[int] = Field(description="The number of letters on the card. The number of letters is followed by the abbreviation 'st' for 'stycken' (pieces/items).")
    enclosures_count: Optional[int] = Field(description="The number of enclosures on the card, if available. The number of enclosures is followed by the abbreviation 'bil.' for 'bilagor' (enclosures).")
    section: Optional[str] = Field(description="The section of the archive where the letters are located, if available. This is typically written in the top right corner of the card. Examples of sections: 'Nord. korresp.'")
    years: List[int] = Field(description="The years in which the letters were written, if available. Expand ranges into individual years (e.g., '1850-1855' should be expanded to 1850, 1851, 1852, 1853, 1854, and 1855).")
    has_undated_letters: Optional[bool] = Field(description="Indicates whether there are undated letters mentioned on the card. Undated letters are indicated by the term 'odat.'.")
    archive: Optional[str] = Field(description="The name of the archive where the letters are stored, if available. This is written below the recipient section on the card. Examples of archives: 'Henrik Hedlunds samling', 'Professor Johan Visings samling', 'Rektor Jalmar Furuskogs papper'")
    reference_numbers: List[str] = Field(description="References to the physical location of the items. These are typically written after the years. Examples of reference numbers: '250:8906', '261:9349'.")
    raw_text: Optional[str] = Field(description="The raw text extracted from the image, if available.")


def process_directory(input_directory, output_directory, start_index, end_index, examples, verbose):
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
            prompt=examples + [Content(role="user", parts=parts)],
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
       print(f"Added {total_images} images tasks file: {output_json_filename}")


def load_examples(data_directory):

    example_content = []    

    for example in sorted(data_directory.glob('*.jpg')):
        with open(example, "rb") as image:            
            base64_string = base64.b64encode(image.read()).decode("utf-8")

        try:
            with open(example.with_suffix('.json'), 'r') as json_file:
                example_data = json.load(json_file)
        except FileNotFoundError:
            print(f"Warning: No JSON file found for example {example.stem}. Skipping this example.")
            continue

        example_input_part = [
            InlineDataPart(type="inlineData", mimeType="image/jpeg", data=base64_string),
            TextPart(type="text", data=TEXT_PROMPT)
        ]

        example_content.append(
            Content(role="user", parts=example_input_part)
        )

        example_output_part = [
            TextPart(type="text", data=json.dumps(example_data))
        ]

        example_content.append(
            Content(role="model", parts=example_output_part)
        )        

    return example_content
    

if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Process images in a directory.")
    parser.add_argument("--input_directory", type=Path, help="Path to the image directory")
    parser.add_argument("--output_directory", type=Path, help="Path to where to put the json output")
    parser.add_argument("--start_index", type=int, default=0, help="Starting index of images to process")
    parser.add_argument("--end_index", type=int, default=-1, help="Ending index of images to process (-1 for all)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed processing messages")

    args = parser.parse_args()

    # examples = load_examples(DATA_DIR)
    examples = []

    process_directory(args.input_directory, args.output_directory, args.start_index, args.end_index, examples, args.verbose)