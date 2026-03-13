from sqlalchemy import delete
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status
import models  # Importing the models.py file we just created


# region GET
# ? User Info Related
def get_user_details(db: Session, user_id: int):
    """
    Requirements: View own details AND View other user's details.
    Pass the current user's ID for "own", or another ID for "other".
    """
    return db.query(models.User).filter(models.User.userid == user_id).first()


def get_user_by_name(db: Session, user_name: str):
    return db.query(models.User).filter(models.User.user_name == user_name).first()


def get_author_details(db: Session, author_id: int):
    """
    Requirement: View author details.
    """
    return db.query(models.Author).filter(models.Author.author_id == author_id).first()


def get_author_by_name(db: Session, author_name: str):
    return db.query(models.Author).filter(models.Author.author_name == author_name)


# ? Playlist Related
def get_user_playlists(db: Session, user_id: int):
    """
    Requirements: View own playlists AND View other user's playlists.
    """
    return db.query(models.Playlist).filter(models.Playlist.userid == user_id).all()


def get_playlists_by_name(db: Session, playlist_title: str):
    return (
        db.query(models.Playlist)
        .filter(models.Playlist.playlist_title == playlist_title)
        .all()
    )


def get_playlist_with_songs(db: Session, playlist_id: int):
    """
    Requirement: View songs in a playlist.

    Note: We use `joinedload` here. This tells SQLAlchemy to fetch the
    playlist AND all of its associated songs in a single, efficient
    database query, rather than querying the database again when you
    try to access `playlist.songs`.
    """
    return (
        db.query(models.Playlist)
        .options(joinedload(models.Playlist.songs))
        .filter(models.Playlist.playlist_id == playlist_id)
        .first()
    )


# ? Album Related
def get_author_albums(db: Session, author_id: int):
    """
    Requirement: View albums made by author.
    """
    return db.query(models.Album).filter(models.Album.author_id == author_id).all()


def get_album_by_name(db: Session, album_name: str):
    album = db.query(models.Album).filter(models.Album.album_name == album_name).first()
    if album is None:
        raise HTTPException(status_code=404, detail="Album not found.")
    return album


def get_author_songs(db: Session, author_id: int):
    """
    Requirement: View songs made by author
    """
    return db.query(models.Song).filter(models.Song.author_id == author_id).all()


def get_album_songs(db: Session, album_id: int):
    """
    Requirement: View songs in an album.
    """
    return db.query(models.Song).filter(models.Song.album_id == album_id).all()


# ? Song Related
def get_songs_by_name(db: Session, song_title: str):
    return db.query(models.Song).filter(models.Song.song_title == song_title).limit(20)


def get_all_song(db: Session):
    return db.query(models.Song).limit(100)


# endregion


# region POST
def create_playlist(db: Session, playlist_data: models.Playlist):
    db.add(playlist_data)
    db.commit()


def create_album(db: Session, album_data: models.Album):
    db.add(album_data)
    db.commit()


def create_song(db: Session, song_data: models.Song):
    db.add(song_data)
    db.commit()


# endregion


# region PUT
def add_song_to_playlist(db: Session, playlist_id: int, song_id: int):
    playlist = (
        db.query(models.Playlist)
        .filter(models.Playlist.playlist_id == playlist_id)
        .first()
    )
    song = db.query(models.Song).filter(models.Song.song_id == song_id).first()

    if song is None:
        raise HTTPException(status_code=404, detail="Song not found.")

    playlist.songs.append(song)
    db.commit()

    return True


def add_song_to_album(db: Session, album_id: int, song_id: int):
    song = db.query(models.Song).filter(models.Song.song_id == song_id).first()
    song.album_id = album_id
    db.commit()


def remove_song_from_playlist(db: Session, playlist_id: int, song_id: int):
    delete_link_stmt = delete(models.playlists_songs).where(
        models.playlists_songs.c.playlist_id == playlist_id
        and models.playlists_songs.c.song_id == song_id
    )
    db.execute(delete_link_stmt)
    db.commit()


def remove_song_from_album(db: Session, song_id: int):
    song = db.query(models.Song).filter(models.Song.song_id == song_id)
    song.album_id = None
    db.commit()


# endregion


# region DELETE
def delete_song(db: Session, song_id: int):
    song = db.query(models.Song).filter(models.Song.song_id == song_id).first()
    # ? The playlist-song records are automatically deleted
    # ? Check models.py
    db.delete(song)
    db.commit()


def delete_playlist(db: Session, playlist_id: int):
    playlist = (
        db.query(models.Playlist)
        .filter(models.Playlist.playlist_id == playlist_id)
        .first()
    )
    # ? The playlist-song records are automatically deleted
    # ? Check models.py
    db.delete(playlist)
    db.commit()


def delete_album(db: Session, album_id: int):
    album = db.query(models.Album).filter(models.Album.album_id == album_id).first()
    # ? Corresponding songs will have their author_id automatically set to NULL
    # ? Check models.py
    db.delete(album)
    db.commit()


# endregion


# region Utilities
def is_own_playlist(db: Session, userid: int, playlist_id: int):
    playlist = (
        db.query(models.Playlist)
        .filter(models.Playlist.playlist_id == playlist_id)
        .first()
    )
    if playlist is None:
        raise HTTPException(status_code=404, detail="Playlist not found.")
    return playlist.userid == userid


def is_own_song(db: Session, author_id: int, song_id: int):
    song = db.query(models.Song).filter(models.Song.song_id == song_id).first()
    if song is None:
        raise HTTPException(status_code=404, detail="Song not found.")
    return song.author_id == author_id


def is_own_album(db: Session, author_id: int, album_id: int):
    album = db.query(models.Album).filter(models.Album.album_id == album_id).first()
    if album is None:
        raise HTTPException(status_code=404, detail="Album not found.")
    return album.author_id == author_id


def may_remove_song_from_album(db: Session, author_id: int, song_id: int):
    # ? Check if both song and album belong to this author
    song = db.query(models.Song).filter(models.Song.song_id == song_id).first()
    album = (
        db.query(models.Album).filter(models.Album.album_id == song.album_id).first()
    )

    return song.author_id == author_id and album.author_id == author_id


# endregion


## DEBUG
def get_all_playlists_songs(db: Session):
    # Query the raw association table
    records = db.query(models.playlists_songs).all()

    # Convert the raw rows (which act like tuples) into dictionaries
    return [{"playlist_id": row.playlist_id, "song_id": row.song_id} for row in records]
