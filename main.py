import requests
import json
import csv
import argparse
import logging
import sys

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_config(config_path='config.json'):
    """Loads the configuration from a JSON file."""
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        logging.error(f"Configuration file not found at {config_path}")
        sys.exit(1)
    except json.JSONDecodeError:
        logging.error(f"Invalid JSON in configuration file: {config_path}")
        sys.exit(1)

def invoke(url, action, params=None):
    """Invokes an action on the AnkiConnect API."""
    payload = {
        "action": action,
        "version": 6,
        "params": params or {}
    }
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()  # Raise an exception for bad status codes
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Error connecting to AnkiConnect: {e}")
        return None

def deck_exists(url, deck_name):
    """Checks if a deck exists in Anki."""
    result = invoke(url, "deckNames")
    return result and deck_name in result.get("result", [])

def create_deck(url, deck_name):
    """Creates a new deck in Anki."""
    params = {"deck": deck_name}
    result = invoke(url, "createDeck", params)
    if result and result.get("error") is None:
        logging.info(f"Successfully created deck: {deck_name}")
        return True
    else:
        error = result.get("error") if result else "Unknown error"
        logging.error(f"Failed to create deck: {deck_name}. Reason: {error}")
        return False

def model_exists(url, model_name):
    """Checks if a model exists in Anki."""
    result = invoke(url, "modelNames")
    return result and model_name in result.get("result", [])

def create_model(url, model_name):
    """Creates a new model in Anki."""
    params = {
        "modelName": model_name,
        "inOrderFields": ["Word", "Meaning", "Example"],
        "css": ".card { font-family: arial; font-size: 20px; text-align: center; color: black; background-color: white; }",
        "cardTemplates": [
            {
                "Name": "Card 1",
                "Front": "{{Word}}",
                "Back": "{{FrontSide}}\n\n<hr id=answer>\n\n{{Meaning}}\n\n<br><br>\n\n{{Example}}"
            }
        ]
    }
    result = invoke(url, "createModel", params)
    if result and result.get("error") is None:
        logging.info(f"Successfully created model: {model_name}")
        return True
    else:
        error = result.get("error") if result else "Unknown error"
        logging.error(f"Failed to create model: {model_name}. Reason: {error}")
        return False

def add_note(config, word, meaning, example):
    """Adds a new note to Anki."""
    note = {
        "deckName": config.get("deck_name", "Default"),
        "modelName": config.get("model_name", "Basic"),
        "fields": {
            "Word": word,
            "Meaning": meaning,
            "Example": example,
        },
        "tags": config.get("tags", [])
    }
    result = invoke(config["anki_connect_url"], "addNote", {"note": note})
    if result and result.get("error") is None:
        logging.info(f"Successfully added word: {word}")
        return True
    else:
        error = result.get("error") if result else "Unknown error"
        logging.error(f"Failed to add word: {word}. Reason: {error}")
        return False

def process_csv(config, csv_path):
    """Processes a CSV file and adds the words to Anki."""
    anki_url = config["anki_connect_url"]
    deck_name = config.get("deck_name", "Default")
    model_name = config.get("model_name", "Basic")

    if not deck_exists(anki_url, deck_name):
        logging.info(f"Deck '{deck_name}' not found. Attempting to create it.")
        if not create_deck(anki_url, deck_name):
            logging.error(f"Could not create deck '{deck_name}'. Aborting.")
            return

    if not model_exists(anki_url, model_name):
        logging.info(f"Model '{model_name}' not found. Attempting to create it.")
        if not create_model(anki_url, model_name):
            logging.error(f"Could not create model '{model_name}'. Aborting.")
            return

    try:
        with open(csv_path, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                word = row.get("Word")
                meaning = row.get("Meaning")
                example = row.get("Example")
                if not all([word, meaning, example]):
                    logging.warning(f"Skipping row due to missing data: {row}")
                    continue
                add_note(config, word, meaning, example)
    except FileNotFoundError:
        logging.error(f"CSV file not found at {csv_path}")
    except Exception as e:
        logging.error(f"An error occurred while processing the CSV file: {e}")

def main():
    """Main function to run the script."""
    parser = argparse.ArgumentParser(description="Add notes to Anki from a CSV file.")
    parser.add_argument(
        "csv_file",
        nargs="?",
        default="resources/words.csv",
        help="Path to the CSV file (default: resources/words.csv)"
    )
    parser.add_argument(
        "--config",
        default="config.json",
        help="Path to the configuration file (default: config.json)"
    )
    args = parser.parse_args()

    config = load_config(args.config)
    if config:
        process_csv(config, args.csv_file)

if __name__ == "__main__":
    main()