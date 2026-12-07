import os
import json
import argparse
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TOKEN = os.path.join(SCRIPT_DIR, "token.json")


def get_youtube_service(token_path: str):
    if not os.path.exists(token_path):
        raise FileNotFoundError(
            f"Token tidak ditemukan di {token_path}. Jalankan auth_local.py dulu di laptop/PC untuk mendapatkan token.json."
        )
    creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token_path, "w") as f:
            f.write(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def upload_video(
    video_path: str,
    title: str,
    description: str = "",
    tags: list = None,
    category_id: str = "27",
    language: str = "id",
    privacy: str = "private",
    made_for_kids: bool = False,
    publish_at: str = None,
    thumbnail_path: str = None,
    playlist_id: str = None,
    token_path: str = DEFAULT_TOKEN,
):
    youtube = get_youtube_service(token_path)

    status_obj = {
        "privacyStatus": "private" if publish_at else privacy,
        "selfDeclaredMadeForKids": made_for_kids,
    }
    if publish_at:
        status_obj["publishAt"] = publish_at

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags or [],
            "categoryId": str(category_id),
            "defaultLanguage": language,
            "defaultAudioLanguage": language,
        },
        "status": status_obj,
    }

    media = MediaFileUpload(video_path, chunksize=1024 * 1024 * 4, resumable=True)
    request = youtube.videos().insert(
        part="snippet,status", body=body, media_body=media
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%")

    video_id = response["id"]
    print(f"Video berhasil di-upload! ID: {video_id}")
    print(f"URL: https://youtu.be/{video_id}")
    print(f"Studio: https://studio.youtube.com/video/{video_id}/edit")

    if thumbnail_path and os.path.exists(thumbnail_path):
        youtube.thumbnails().set(
            videoId=video_id, media_body=MediaFileUpload(thumbnail_path)
        ).execute()
        print(f"Thumbnail berhasil dipasang: {thumbnail_path}")

    if playlist_id:
        youtube.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": playlist_id,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        ).execute()
        print(f"Video ditambahkan ke playlist: {playlist_id}")

    return video_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload video ke YouTube via Data API v3")
    parser.add_argument("--video", required=True, help="Path file video (.mp4)")
    parser.add_argument("--meta", help="Path file JSON metadata (title, description, tags, category_id, language, privacy, made_for_kids, thumbnail, playlist_id)")
    parser.add_argument("--title", help="Judul video")
    parser.add_argument("--description", default="", help="Deskripsi video")
    parser.add_argument("--tags", default="", help="Tags dipisah koma")
    parser.add_argument("--category", default="27", help="Category ID (27=Education, 22=People & Blogs, 28=Science & Tech)")
    parser.add_argument("--language", default="id", help="Bahasa default (id/en)")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    parser.add_argument("--publish-at", help="Jadwal tayang ISO-8601 (mis. 2026-12-22T05:00:00+07:00)")
    parser.add_argument("--made-for-kids", action="store_true")
    parser.add_argument("--thumbnail", help="Path file thumbnail (.jpg/.png)")
    parser.add_argument("--playlist", help="Playlist ID")
    parser.add_argument("--token", default=DEFAULT_TOKEN, help="Path ke token.json")

    args = parser.parse_args()

    meta = {}
    if args.meta and os.path.exists(args.meta):
        with open(args.meta, "r", encoding="utf-8") as f:
            meta = json.load(f)

    title = args.title or meta.get("title")
    if not title:
        raise ValueError("Judul video (--title atau 'title' di --meta) wajib diisi.")

    tags = (
        [t.strip() for t in args.tags.split(",") if t.strip()]
        if args.tags
        else meta.get("tags", [])
    )

    upload_video(
        video_path=args.video,
        title=title,
        description=args.description or meta.get("description", ""),
        tags=tags,
        category_id=meta.get("category_id", args.category),
        language=meta.get("language", args.language),
        privacy=meta.get("privacy", args.privacy),
        made_for_kids=meta.get("made_for_kids", args.made_for_kids),
        publish_at=args.publish_at or meta.get("publish_at"),
        thumbnail_path=args.thumbnail or meta.get("thumbnail"),
        playlist_id=args.playlist or meta.get("playlist_id"),
        token_path=args.token,
    )
