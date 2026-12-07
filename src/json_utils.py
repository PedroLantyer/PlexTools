import json
from pathlib import Path
from typing import cast
import tkinter as tk
from tkinter import filedialog
from plexapi.audio import Track
from plexapi.video import Video
from plexapi.server import PlexServer
from plexapi.exceptions import NotFound
from music import Track_Data_From_JSON

def get_json_file_path():
    root = tk.Tk()

    # HIDE THE BASE TKINTER WINDOW
    root.withdraw()
    root.attributes("-topmost", True)
    # HIDE THE BASE TKINTER WINDOW

    file_path = filedialog.askopenfilename(title="Select JSON file", filetypes=[("JSON files", "*.json")])
    root.destroy()

    if not file_path:
        return None
    return Path(file_path)

def get_playlist_items_from_json(file_path: str):
    try:
        with open(file_path, encoding="utf-8") as file:
            content = cast(list[dict], json.load(file))
            items_for_new_playlist: list[Track_Data_From_JSON] = []   

            if bool(content) and isinstance(content, list) and all(isinstance(e, dict) for e in content): # Checks if content of the JSON is a list of dicts that is not empty
                for item in content:
                    lower_case_keys = set(item.keys())
                    if not {"id", "title"}.issubset(lower_case_keys):
                        raise Exception("Invalid keys for JSON. JSON needs to include the attributes \"id\" and \"title\" for each object")
                    items_for_new_playlist.append(Track_Data_From_JSON(title=item["title"], id=int(item["id"])))
                return items_for_new_playlist
            else:
                raise Exception("Empty or Invalid")

    except ValueError:
        print("Invalid id for one or more keys")
        return None

    except Exception as err:
        print(err)
        return None  

def get_items_based_on_json(server: PlexServer, metadata_for_tracks: list[Track_Data_From_JSON]):
    items: list[Track | Video] = []
    item_count = len(metadata_for_tracks)
    for i, metadata in enumerate(metadata_for_tracks, 1):
        try: 
            item = cast(Track | Video, server.fetchItem(metadata["id"]))
            items.append(item)
            print(f"Added item: {item.title}")
            print(f"Progress: {i}/{item_count}")
        except NotFound:
            print(f"WARNING: {metadata["title"]} not found in server")
        except Exception as err:
            print(err)

    """
    PENDING:    
    ids_found = set([item.ratingKey for item in items])
    mismatches = [metadata for metadata in metadata_for_tracks if metadata["id"] in ids_found]

    if len(mismatches):
        print(f"Found {len(mismatches)} mismatches")
        option_chosen = input(f"Type \"ALL\" to add all anyway, \"NONE\" to skip all or anything else to decide for each case: ").strip().lower()

        if option_chosen == "none":
            metadata
            

    print(mismatches) 
    """

    return items

def get_json_save_path(default_name: str = "", extension: str = ".json", filetype_description:str = "JSON files") -> Path:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    save_path = filedialog.asksaveasfilename(initialfile=default_name, defaultextension=extension, filetypes=[(filetype_description, extension)])
    root.destroy()

    if not save_path:
        save_path = Path.home()
        dl_path = save_path.joinpath("Downloads")

        if dl_path.exists():
            save_path = dl_path

        save_path = save_path.joinpath(f"Untitled{extension}")
        print(f"Since no path was defined, file was saved to:\n{save_path}")

    return save_path

def save_list_of_dict_as_json(content: list[dict], json_output_path = Path, append: bool = False):
    try:
        mode = "w" if not append else "a"
        
        with open(json_output_path, mode, encoding="utf-8") as json_file:
            json.dump(content, json_file, indent=4)

        print(f"Wrote JSON file to {str(json_output_path)}")
    
    except Exception as err:
        print(err)
        print("Failed to write JSON file")