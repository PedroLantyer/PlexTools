import os, re
from pathlib import Path
from dotenv import load_dotenv
from typing import cast, Literal
from datetime import datetime
from time import sleep
from plexapi.server import PlexServer
from plexapi.library import Library, LibrarySection
from plexapi.playlist import Playlist
from plexapi.audio import Artist, Album, Track
from plexapi.video import Movie
from plexapi.exceptions import Unauthorized, NotFound, BadRequest
from music import Artist_Data, sort_audio_tracks_for_all_artists
#from movie import Movie_Data
from playlist import *
from json_utils import *

def get_target_section_id() -> int:
    print("Sections available:")
    for section in sections:
        print(section["title"])
    print("\n")
    
    while(True):
            selected_section_title = input("Insert Target Section Title: ").strip().lower()
            match = [section for section in sections if section["title"].lower()==selected_section_title]
            if not match:
                print("Section not found", end="\n\n")
            else:
                return match[0]["id"]

def connect_to_server():
    try:
        server = PlexServer(PLEX_URL, PLEX_TOKEN)
        return server
    except Exception as error:
        if isinstance(error, Unauthorized):
            print("ERROR 401: Unauthorized")
        elif isinstance(error, NotFound):
            print("ERROR 404: Not Found")
        elif isinstance(error, BadRequest):
            print("ERROR 400: Bad Request")
        else:
            print(error)
        print("Failed to connect to PLEX Server\nExiting")
        exit(1)

def get_artist_task() -> Literal["Sort tracks for all artists", "Save playlist item data to JSON", "Add playlist from JSON", "Add Tracks To Playlist from JSON", "Sort Playlist By Added At", "Get Tracks For Artist", "Find Duplicate Tracks", "Sort Playlist Based On JSON"]:
    while True:
        TASK_OPTIONS = ("Sort tracks for all artists", "Save playlist item data to JSON", "Add playlist from JSON", "Add Tracks To Playlist from JSON", "Sort Playlist By Added At", "Get Tracks For Artist", "Find Duplicate Tracks", "Sort Playlist Based On JSON")

        print("SELECT CHOSEN TASK")
        for i, task in enumerate(TASK_OPTIONS, 1):
            print(f"{i} - {task}")
        print("0 - EXIT")

        option_chosen = input("Chosen Option: ").strip()
        if not len(option_chosen):
            print("Couldn't Understand. Try again", end="\n\n")
        else:
            try:
                fp = float(option_chosen)
                option = int(fp)
                if option == 0:
                    return "EXIT"
                if option >= 1 and option <= len(TASK_OPTIONS):
                    return TASK_OPTIONS[option - 1]
                print("Couldn't Understand. Try again", end="\n\n")
            except:
                print("Couldn't Understand. Try again", end="\n\n")          

def get_video_task() -> Literal["Remove Duplicate Playlists", "Sort Playlist", "Save playlist item data to JSON", "Add playlist from JSON", "Add Smart Playlists From JSON", "Duplicate Playlist", "Get list of Playlists", "Refetch Playlists", "Export Smart Playlist Filters", "Batch Rename Playlists", "Get mismatches between file name and video title", "Sort Playlist Based On JSON"]:
    while True:
        TASK_OPTIONS = ("Remove Duplicate Playlists", "Sort Playlist", "Save playlist item data to JSON", "Add playlist from JSON", "Add Smart Playlists From JSON", "Duplicate Playlist", "Get list of Playlists", "Refetch Playlists", "Export Smart Playlist Filters", "Batch Rename Playlists", "Get mismatches between file name and video title", "Sort Playlist Based On JSON")

        print("SELECT CHOSEN TASK")
        for i, task in enumerate(TASK_OPTIONS, 1):
            print(f"{i} - {task}")
        print("0 - EXIT")

        option_chosen = input("Chosen Option: ").strip()
        if not len(option_chosen):
            print("Couldn't Understand. Try again", end="\n\n")
        else:
            try:
                fp = float(option_chosen)
                option = int(fp)
                if option == 0:
                    return "EXIT"
                if option >= 1 and option <= len(TASK_OPTIONS):
                    return TASK_OPTIONS[option - 1]
                print("Couldn't Understand. Try again", end="\n\n")
            except:
                print("Couldn't Understand. Try again", end="\n\n")          

def get_all_videos_in_last_two_hours():
    videos = cast(list[Movie], selected_section.all())
    min_date = datetime.fromtimestamp(int(datetime.now().timestamp()) - 7200)
    videos_in_time_range = [video for video in videos if video.addedAt >= min_date]
    videos_in_time_range.sort(key=lambda v: v.title)
    
    file_data: list[dict] = [{"title": video.title, "path": video.locations[0]} for video in videos_in_time_range if len(video.locations)]
    print(f"Found {len(videos_in_time_range)} Videos")
    
    save_path = get_json_save_path(default_name="Videos")
    save_list_of_dict_as_json(file_data, save_path)

if __name__ == "__main__":
    load_dotenv()
    PLEX_URL = os.getenv("PLEX_URL")
    PLEX_TOKEN = os.getenv("PLEX_TOKEN")

    print(f"Connecting to PLEX Server. Please wait")
    server = connect_to_server()
    print(f"Connected to PLEX Server at: {PLEX_URL}", end="\n\n")
    lib: Library = server.library

    sections = [{"id": sect.key, "title": sect.title, "type": sect.type} for sect in lib.sections()]
    sections.sort(key=lambda x: x["title"])

    target_section_id = get_target_section_id()
    selected_section = cast(LibrarySection, lib.sectionByID(target_section_id))
    section_type = cast(Literal["movie", "photo", "show", "artist"], selected_section.type)

    match section_type:
        case "movie":
            playlists: list[Playlist] = selected_section.playlists()
            data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]

            while True:
                task = get_video_task()
                match task:
                    case "Remove Duplicate Playlists":
                        playlists: list[Playlist] = selected_section.playlists()
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]
                        playlists, data_for_playlists = remove_duplicate_playlists(playlists, data_for_playlists)
                        playlists: list[Playlist] = selected_section.playlists()
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]

                    case "Sort Playlist":
                        target_playlist = get_target_playlist(server, data_for_playlists)

                        if isinstance(target_playlist, Playlist):
                            target_playlist = [target_playlist]
                        
                        for playlist in target_playlist:
                            if playlist.smart:
                                print(f"Can't sort Smart Playlist \"{playlist.title}\"")
                            else:
                                sort_target_video_playlist(playlist)

                    case "Save playlist item data to JSON":
                        target_playlist = get_target_playlist(server=server, data_for_playlists=data_for_playlists)

                        if isinstance(target_playlist, Playlist):
                            target_playlist = [target_playlist]

                        for playlist in target_playlist:
                            videos_in_playlist: Video = playlist.items()
                            save_path = get_json_save_path(playlist.title)
                            save_playlist_items_to_json(playlist, "video", save_path)

                    case "Add playlist from JSON":
                        file_path = get_json_file_path()

                        if file_path:
                            items = get_playlist_items_from_json(file_path)
                            if items:
                                playlist_name = file_path.stem
                                videos = get_items_based_on_json(server, items)
                                server.createPlaylist(title=playlist_name, items=videos)
                                playlists: list[Playlist] = selected_section.playlists()
                                data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]
                                print(f"Playlist \"{playlist_name}\" Created")

                    case "Add Smart Playlists From JSON":
                        file_path = get_json_file_path()

                        if file_path:
                            with open(file_path, encoding="utf-8") as file:
                                playlists_from_json: list[dict] = json.load(file)

                            playlists_from_json.reverse()
                            pl_count = len(playlists_from_json)
                            for i, pl in enumerate(playlists_from_json, 1):
                                if i > 1:
                                    sleep(1)
                                server.createPlaylist(title=pl["title"], smart=True, section=selected_section, sort=pl["filters"].get("sort", ["movie.titleSort"]), filters=pl["filters"]["filters"])
                                print(f"Smart Playlist \"{pl["title"]}\" Created")
                                print(f"Progress: {i}/{pl_count}")

                        playlists: list[Playlist] = selected_section.playlists()
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]

                    case "Duplicate Playlist":
                        target_playlist = get_target_playlist(server=server, data_for_playlists=data_for_playlists)
                        
                        if isinstance(target_playlist, Playlist):
                            target_playlist = [target_playlist]

                        playlist_count = len(target_playlist)
                        for i, playlist in enumerate(target_playlist):
                            if playlist.smart:
                                filters: dict = playlist.filters()
                                if i:
                                    sleep(1)
                                server.createPlaylist(title=playlist.title, section=selected_section, smart=True, sort=filters.get("sort"), filters=filters.get("filters"))
                                print(f"Playlist \"{playlist.title}\" Duplicated | Progress: {i+1}/{playlist_count}")
                            else:
                                videos_in_playlist: Video = playlist.items()
                                if videos_in_playlist is not None:
                                    if i:
                                        sleep(1) # Plex only stores seconds in it's DB so a 1 second delay between each addition is necessary to maintain the correct order
                                    server.createPlaylist(title=playlist.title, items=videos_in_playlist)
                                    print(f"Playlist \"{playlist.title}\" Duplicated | Progress: {i+1}/{playlist_count}")

                        playlists: list[Playlist] = selected_section.playlists()
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]

                    case "Get list of Playlists":
                        playlists = cast(list[Playlist], selected_section.playlists())
                        if not playlists:
                            print("No Playlists Found")
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]

                        get_list_of_playlists(data_for_playlists)

                    case "Refetch Playlists":
                        playlists: list[Playlist] = selected_section.playlists()
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]

                    case "Export Smart Playlist Filters":
                        save_path = get_json_save_path("Smart Playlist Filters")

                        playlists: list[Playlist] = selected_section.playlists()
                        smart_playlists: list[Playlist] = [pl for pl in playlists if pl.smart]
                        smart_playlist_count = len(smart_playlists)

                        filters_for_playlists = []
                        
                        for i, pl in enumerate(smart_playlists, 1):
                            d = {"title": pl.title, "filters": pl.filters()}
                            print(f"Got Filter For playlist: {pl.title}")
                            print(f"Progress: {i}/{smart_playlist_count}")
                            filters_for_playlists.append(d)

                        save_list_of_dict_as_json(filters_for_playlists, save_path)

                    case "Batch Rename Playlists":
                        playlists: list[Playlist] = selected_section.playlists()

                        pattern = input("Insert the regex pattern to be replaced: ")
                        replacement = input("Insert the replacement text: ")

                        matches = [pl for pl in playlists if re.match(pattern, pl.title)]
                        match_count = len(matches)

                        for i, pl in enumerate(matches, 1):
                            try:
                                new_title = re.sub(pattern, replacement, pl.title)
                                print(f"RENAMED! OLD TITLE: {pl.title} | NEW TITLE: {new_title} | PROGRESS: {i}/{match_count}")
                                pl.editTitle(new_title)
                            except Exception as err:
                                print(err)
                                print(f"Failed to rename {pl.title}")

                        playlists: list[Playlist] = selected_section.playlists()
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]

                    case "Get mismatches between file name and video title":
                        save_path = get_json_save_path(default_name="Title and Path Mismatches")
                        
                        print("Fetching all videos")
                        videos: list[Movie] = selected_section.all()
                        title_and_paths = [{"title": video.title, "path": Path(video.media[0].parts[0].file)} for video in videos]
                        
                        print("Getting mistmatches")
                        mismatches: list[dict] = []
                        for item in title_and_paths:
                            file_name = cast(Path, item["path"]).stem
                            if file_name.lower() != item["title"].lower():
                                mismatches.append({"title": item["title"], "path": str(item["path"])})

                        print(f"Found {len(mismatches)} mistmatches")
                        save_list_of_dict_as_json(mismatches, save_path)

                    case 'Sort Playlist Based On JSON':
                        json_path = get_json_file_path()
                        if json_path is None:
                            print("No JSON file selected")
                            continue

                        with open(json_path, encoding="utf-8") as file:
                            json_content: list[dict] = json.load(file)
                        json_content = [{"id": video["id"], "title": video["title"].lower()} for video in json_content]

                        playlists: list[Playlist] = selected_section.playlists()
                        
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]
                        data_for_playlists.sort(key= lambda pl: pl.title)
                        
                        for playlist in data_for_playlists:
                            playlist.print_playlist_data()
                        print("\n")

                        target_playlist = get_target_playlist(server, data_for_playlists)

                        pl_data: list[dict] = [{"id": video.ratingKey, "title": video.title.lower()} for video in target_playlist]
                        if not pl_data:
                            print("Target playlist is empty")
                            continue

                        #Find mismatches
                        groups = (pl_data, json_content) if len(pl_data) >= len(json_content) else (json_content, pl_data)
                        mismatch_found = find_mismatched_items_between_playlist_data(groups[0], groups[1], lambda x, video: x["id"]==video["id"] and x["title"]==video["title"])
                        #Find mismatches

                        if not mismatch_found:
                            #Sort the playlist
                            id_order: list[int] = [video["id"] for video in json_content]
                            new_order = [next(filter(lambda x: x.ratingKey == video_id, target_playlist)) for video_id in id_order]

                            target_playlist.moveItem(new_order[0])
                            for i in range(1, len(new_order)):
                                target_playlist.moveItem(new_order[i], after=new_order[i-1])
                            
                            print("Playlist sorted!")
                            #Sort the playlist

                    case _:
                        break

        case "artist":
            while True:
                task = get_artist_task()
                match task:
                    case "Sort tracks for all artists":
                        artists: list[Artist] = selected_section.all()
                        data_for_artists = [Artist_Data(artist, pos=i) for i, artist in enumerate(artists)]
                        sort_audio_tracks_for_all_artists(artists, data_for_artists)


                    case "Save playlist item data to JSON":
                        playlists: list[Playlist] = selected_section.playlists()
                                    
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]
                        data_for_playlists.sort(key= lambda pl: pl.title)
                                    
                        for playlist in data_for_playlists:
                            playlist.print_playlist_data()
                        print("\n")
                                    
                        target_playlist = get_target_playlist(server, data_for_playlists)

                        if isinstance(target_playlist, Playlist):
                            target_playlist = [target_playlist]

                        for playlist in target_playlist:
                            save_path = get_json_save_path(playlist.title)
                            save_playlist_items_to_json(playlist, "music", save_path)

                    case "Add playlist from JSON":
                        file_path = get_json_file_path()

                        if file_path:
                            items = get_playlist_items_from_json(file_path)
                            if items is not None:
                                playlist_name = file_path.stem
                                tracks = get_items_based_on_json(server, items)
                                server.createPlaylist(title=playlist_name, items=tracks)
                                print(f"Playlist \"{playlist_name}\" Created")

                    case "Add Tracks To Playlist from JSON":
                        playlists: list[Playlist] = selected_section.playlists()
                                                            
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]
                        data_for_playlists.sort(key= lambda pl: pl.title)
                                                            
                        for playlist in data_for_playlists:
                            playlist.print_playlist_data()
                        print("\n")
                                                            
                        target_playlist = get_target_playlist(server, data_for_playlists)

                        if isinstance(target_playlist, Playlist):
                            target_playlist = [target_playlist]

                        for playlist in target_playlist:
                            file_path = get_json_file_path()
                            if file_path:
                                items = get_playlist_items_from_json(file_path)
                                if items is not None:
                                    tracks = get_items_based_on_json(server, items)
                                    playlist.addItems(tracks)

                    case "Sort Playlist By Added At":
                        playlists: list[Playlist] = selected_section.playlists()

                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]
                        data_for_playlists.sort(key= lambda pl: pl.title)

                        for playlist in data_for_playlists:
                            playlist.print_playlist_data()
                        print("\n")
                        
                        target_playlist = get_target_playlist(server, data_for_playlists)

                        if isinstance(target_playlist, Playlist):
                            target_playlist = [target_playlist]
                        
                        for playlist in target_playlist:
                            chronologically_sort_target_audio_playlist(playlist)

                    case "Get Tracks For Artist":
                        artists: list[Artist] = selected_section.all()
                        data_for_artists = [Artist_Data(artist, pos=i) for i, artist in enumerate(artists)]

                        target_artist = None
                        while True:
                            target_name = input("Insert target artist name: ").strip().lower()
                            for artist in data_for_artists:
                                if target_name==artist.name.lower():
                                    target_artist=artists[artist.pos]
                                    print(artist.id)
                            
                            if target_artist:
                                break

                        tracks_for_artist: list[Track] = target_artist.tracks()
                        track_list: list[dict] = []
                        for track in tracks_for_artist:
                            temp_album = cast(Album | None, track.album())
                            this_album = temp_album.title if temp_album else ""

                            temp_artist = cast(Artist | None, track.artist())
                            this_artist = temp_artist.title if temp_artist else ""

                            track_list.append({"id": track.ratingKey, "title": track.title, "album": this_album, "artist": this_artist, "addedAt": track.addedAt.isoformat()})

                        if track_list:
                            save_path = get_json_save_path(target_name.title)
                            save_list_of_dict_as_json(track_list, save_path)

                    case "Find Duplicate Tracks":
                        tracks: list[Track] = selected_section.searchTracks()
                        duplicates: list[Track] = []

                        for track in tracks:
                            if len(track.locations) > 1:
                                duplicates.append(track)

                        print(f"Found {len(duplicates)} duplicates")
                        for dupe in duplicates:
                            print(f"DUPLICATE: {dupe.title} | ID: {dupe.ratingKey}")

                    case "Sort Playlist Based On JSON":
                        json_path = get_json_file_path()
                        if json_path is None:
                            print("No JSON file selected")
                            continue

                        with open(json_path, encoding="utf-8") as file:
                            json_content: list[dict] = json.load(file)
                        json_content = [{key: value.lower() if isinstance(value, str) else value for key, value in song.items()} for song in json_content]

                        playlists: list[Playlist] = selected_section.playlists()
                        
                        data_for_playlists = [Playlist_Data(playlist, pos=i) for i, playlist in enumerate(playlists)]
                        data_for_playlists.sort(key= lambda pl: pl.title)
                        
                        for playlist in data_for_playlists:
                            playlist.print_playlist_data()
                        print("\n")
                                                
                        target_playlist = get_target_playlist(server, data_for_playlists)
                        
                        pl_data: list[Track_Data] = [Track_Data(pl, i, True) for i, pl in enumerate(target_playlist)]
                        if not pl_data:
                            print("Target playlist is empty")
                            continue

                        #Find mismatches
                        pl_dicts = cast(list[dict], [x.to_dict(False) for x in pl_data])
                        groups = (pl_dicts, json_content) if len(pl_dicts) >= len(json_content) else (json_content, pl_dicts)
                        mismatch_found = find_mismatched_items_between_playlist_data(groups[0], groups[1], lambda x, song: x["id"] == song["id"] and x["artist"] == song["artist"] and x["title"] == song["title"])
                        #Find mismatches

                        if not mismatch_found:
                            #Sort the playlist
                            id_order: list[int] = [song["id"] for song in json_content]
                            new_order = [next(filter(lambda x: x.ratingKey == song_id, target_playlist)) for song_id in id_order]

                            target_playlist.moveItem(new_order[0])
                            for i in range(1, len(new_order)):
                                target_playlist.moveItem(new_order[i], after=new_order[i-1])

                            print("Playlist sorted!")
                            #Sort the playlist

                    case _:
                        break

        case _:
            print("No utilities for photo and show libraries")

    print("Goodbye")