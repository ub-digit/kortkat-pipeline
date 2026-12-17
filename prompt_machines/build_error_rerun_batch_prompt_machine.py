from pathlib import Path
import argparse
import json

BASE_JOBS_DIR = Path("jobs")


def extract_failed_batch_tasks(directory_pattern="phase1_unqualified_verification_batch*", output_directory=None):
    base_path = BASE_JOBS_DIR
    
    
    batch_job_dirs = sorted([d for d in base_path.glob(directory_pattern) if d.is_dir()])
    
    if not batch_job_dirs:
        print(f"No directories found matching pattern: {directory_pattern}")
        return

    extracted_failed_tasks = []

    for batch_job_dir in batch_job_dirs:
        fail_dir = batch_job_dir / "parse" / "fail"
        job_tasks_file = batch_job_dir / "job_tasks.json"
        
        # Verify required paths exist
        if not fail_dir.exists() or not job_tasks_file.exists():
            print(f"Skipping {batch_job_dir.name}: missing 'parse/fail/' or 'job_tasks.json'")
            continue

        failed_stems = fail_dir.glob("*.json")

        if not failed_stems:
            print(f"No failed json files found in {fail_dir}")
            continue

        keys = []
        
        for stem in failed_stems:
            stem_name = stem.name            
            keys.append(stem_name.rsplit("_", 2)[0])

        # print(f"Extracted keys for failed tasks: {keys}")
        
        try:
            with open(job_tasks_file, 'r', encoding='utf-8') as f:
                job_tasks = json.load(f)
        except json.JSONDecodeError:
            print(f"Error: Could not parse {job_tasks_file}. Skipping.")
            continue

        if not isinstance(job_tasks, list):
            print(f"Error: {job_tasks_file.name} is not a JSON list. Skipping.")
            continue

        tasks_by_key = {
            task["key"]: task 
            for task in job_tasks 
            if isinstance(task, dict) and "key" in task
        }
        
        for key in keys:            
            if key in tasks_by_key:
                extracted_failed_tasks.append(tasks_by_key[key])
            else:
                print(f"Warning: '{key}' found in fails but missing from {job_tasks_file.name}")

            
    print(f"Extracted {len(extracted_failed_tasks)} failed tasks to job_tasks.json.")

    output_file = output_directory / "job_tasks.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(extracted_failed_tasks, f, indent=4)


if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Verify the matches by generating prompts for the model to assess whether the information in the extracted data from the catalog card matches the information in the record at the provided URL.")
    parser.add_argument("--output_directory", type=Path, help="Path to the batch job to run the verification task")
    parser.add_argument("--source_batch_jobs_pattern", type=str, help="Pattern to match the batch job directories containing the matches to verify")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed processing messages")

    args = parser.parse_args()

    output_directory = args.output_directory.expanduser().resolve()
    
    extract_failed_batch_tasks(args.source_batch_jobs_pattern, output_directory)