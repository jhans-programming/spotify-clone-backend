# schemas.py
from pydantic import BaseModel, ConfigDict
from datetime import date
from typing import List


# region Response Schemas
class UserResponse(BaseModel):
    userid: int
    user_name: str
    date_joined: date

    model_config = ConfigDict(from_attributes=True)


class AuthorResponse(BaseModel):
    author_id: int
    date_joined: date
    author_name: str

    model_config = ConfigDict(from_attributes=True)


class SongResponse(BaseModel):
    song_id: int
    song_title: str
    created_at: date | None = None
    author_id: int
    album_id: int | None

    model_config = ConfigDict(from_attributes=True)


class PlaylistResponse(BaseModel):
    playlist_id: int
    playlist_title: str
    created_at: date | None = None
    userid: int

    model_config = ConfigDict(from_attributes=True)


class AlbumResponse(BaseModel):
    album_id: int
    album_name: str
    created_at: date
    author_id: int

    model_config = ConfigDict(from_attributes=True)


# Schema for a playlist that includes its songs
class PlaylistWithSongsResponse(PlaylistResponse):
    songs: List[SongResponse] = []


# endregion


# region Auth Schemas
class UserCreate(BaseModel):
    user_name: str
    password: str  # Plain text password coming from the user's form
    role: str = "user"


class Token(BaseModel):
    access_token: str
    token_type: str


# endregion


# region Create Schemas
class SongCreate(BaseModel):
    song_title: str


class AlbumCreate(BaseModel):
    album_name: str


class PlaylistCreate(BaseModel):
    playlist_title: str


# endregion


## DEBUG
class PlaylistSongDebug(BaseModel):
    playlist_id: int
    song_id: int
