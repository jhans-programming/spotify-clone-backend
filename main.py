# region imports
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import date
from fastapi.security import OAuth2PasswordRequestForm

import crud
import schemas
from deps import get_db, get_current_user, get_current_author
from database import engine
import models
from security import get_password_hash
from security import verify_password, create_access_token

# endregion

models.Base.metadata.create_all(bind=engine)

app = FastAPI()


# region Auth Routes
@app.post(
    "/register",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    REGISTER NEW ACCOUNT
    """
    # 1. Check if the user alviewy exists
    existing_user = (
        db.query(models.User).filter(models.User.user_name == user.user_name).first()
    )
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username alviewy registered",
        )

    if user.role not in ["user", "author"]:
        raise HTTPException(status_code=400, detail="Invalid role specified.")

    # 2. Hash the password
    hashed_pwd = get_password_hash(user.password)

    # 3. Create the database model
    new_user = models.User(
        user_name=user.user_name,
        hashed_password=hashed_pwd,
        role=user.role,
        date_joined=date.today(),
    )

    # 4. Save to database
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    if user.role == "author":
        new_author = models.Author(
            author_name=user.user_name,
            date_joined=date.today(),
            user_id=new_user.userid,
        )

        db.add(new_author)
        db.commit()

    return new_user


@app.post("/login", response_model=schemas.Token)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """
    LOGIN
    """
    # 1. Find the user in the database
    user = (
        db.query(models.User)
        .filter(models.User.user_name == form_data.username)
        .first()
    )

    # 2. Verify the user exists AND the password is correct
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 3. Generate the JWT token
    # (We store the username in the "sub" (subject) claim of the token)
    access_token = create_access_token(data={"sub": user.user_name})

    # 4. Return the standard OAuth2 token response
    return {"access_token": access_token, "token_type": "bearer"}


# endregion


# region GET Routes
@app.get("/users/me", response_model=schemas.UserResponse)
def view_self_info(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """
    GET SELF PROFILE INFO
    """
    user = crud.get_user_details(db, current_user.userid)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return user


@app.get("/users/{user_name}", response_model=schemas.UserResponse)
def view_user_info(user_name: str, db: Session = Depends(get_db)):
    """
    SEARCH OTHER USER BY NAME
    """
    user = crud.get_user_by_name(db, user_name)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return user


@app.get("/users/me/playlists", response_model=List[schemas.PlaylistResponse])
def view_own_playlists(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """
    VIEW OWN PLAYLISTS
    """
    playlists = crud.get_user_playlists(db, user_id=current_user.userid)
    # If the user has no playlists, returning an empty list [] is standard practice
    return playlists


@app.get("/users/{user_id}/playlists", response_model=List[schemas.PlaylistResponse])
def view_user_playlists(user_id: int, db: Session = Depends(get_db)):
    """
    VIEW OTHER USER'S PLAYLISTS
    """
    playlists = crud.get_user_playlists(db, user_id=user_id)
    # If the user has no playlists, returning an empty list [] is standard practice
    return playlists


@app.get("/songs/", response_model=List[schemas.SongResponse])
def get_all_songs(db: Session = Depends(get_db)):
    """
    GET ALL SONGS
    """
    return crud.get_all_song(db)


@app.get("/songs/{song_title}", response_model=List[schemas.SongResponse])
def get_songs_by_name(song_title: str, db: Session = Depends(get_db)):
    """
    SEARCH SONGS BY TITLE (SONGS MAY HAVE THE SAME TITLE)
    """
    return crud.get_songs_by_name(db, song_title)


@app.get("/playlists/{playlist_title}", response_model=List[schemas.PlaylistResponse])
def view_playlist_details(playlist_title: str, db: Session = Depends(get_db)):
    """
    SEARCH PLAYLISTS BY NAME (PLAYLISTS MAY HAVE THE SAME TITLE)
    """
    playlist = crud.get_playlists_by_name(db, playlist_title=playlist_title)

    return playlist


@app.get(
    "/playlists/{playlist_id}/songs", response_model=schemas.PlaylistWithSongsResponse
)
def view_playlist_with_songs(playlist_id: int, db: Session = Depends(get_db)):
    """
    VIEW SONGS IN A PLAYLIST
    """
    playlist = crud.get_playlist_with_songs(db, playlist_id=playlist_id)

    if playlist is None:
        raise HTTPException(status_code=404, detail="Playlist not found")

    # Because we used `joinedload` in our CRUD function, `playlist.songs`
    # is alviewy populated. Pydantic will automatically map this to our
    # PlaylistWithSongsResponse schema!
    return playlist


@app.get("/authors/me", response_model=schemas.AuthorResponse)
def view_self_author_details(
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    FOR AUTHOR TO VIEW THEIR 'AUTHOR-DETAILS'
    """
    author = crud.get_author_details(db, current_author.author_id)

    if author is None:
        raise HTTPException(status_code=404, detail="Author not found")

    return author


@app.get("/authors/{author_name}", response_model=schemas.AuthorResponse)
def view_author_details(author_name: str, db: Session = Depends(get_db)):
    """
    SEARCH AUTHOR BY NAME
    """
    author = crud.get_author_by_name(db, author_name)

    if author is None:
        raise HTTPException(status_code=404, detail="Author not found")

    return author


@app.get("/authors/me/albums", response_model=List[schemas.AlbumResponse])
def view_own_albums(
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    VIEW OWN ALBUMS
    """
    albums = crud.get_author_albums(db, author_id=current_author.author_id)

    return albums


@app.get("/authors/{author_id}/albums", response_model=schemas.AlbumResponse)
def view_author_albums(author_id: int, db: Session = Depends(get_db)):
    """
    VIEW OTHER AUTHOR'S ALBUMS
    """
    albums = crud.get_author_albums(db, author_id=author_id)

    return albums


@app.get("/authors/me/songs", response_model=List[schemas.SongResponse])
def view_own_songs(
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    VIEW OWN SONGS
    """
    songs = crud.get_author_songs(db, author_id=current_author.author_id)

    return songs


@app.get("/authors/{author_id}/songs", response_model=List[schemas.SongResponse])
def view_author_songs(author_id: int, db: Session = Depends(get_db)):
    """
    VIEW OTHER AUTHOR SONGS
    """
    songs = crud.get_author_songs(db, author_id=author_id)

    return songs


@app.get("/albums/{album_name}", response_model=schemas.AlbumResponse)
def get_album_by_name(album_name: str, db: Session = Depends(get_db)):
    """
    SEARCH FOR ALBUM BY NAME
    """
    return crud.get_album_by_name(db, album_name=album_name)


@app.get("/albums/{album_id}/songs", response_model=List[schemas.SongResponse])
def view_album_songs(album_id: int, db: Session = Depends(get_db)):
    """
    VIEW ALBUM SONGS
    """
    songs = crud.get_album_songs(db, album_id=album_id)

    return songs


# endregion


# region POST requests
@app.post("/playlists/")
def create_playlist(
    playlist_model: schemas.PlaylistCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    CREATE A NEW PLAYLIST
    """
    playlist_data = playlist_model.model_dump()

    playlist_data = models.Playlist(
        playlist_title=playlist_data["playlist_title"],
        created_at=date.today(),
        userid=current_user.userid,
    )

    crud.create_playlist(db, playlist_data)

    return {"message": "Playlist created successfully."}


@app.post("/songs/")
def create_song(
    song_model: schemas.SongCreate,
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    CREATE A NEW SONG
    """
    song_data = song_model.model_dump()

    song_data = models.Song(
        song_title=song_data["song_title"],
        created_at=date.today(),
        author_id=current_author.author_id,
        album_id=None,
    )

    crud.create_song(db, song_data)

    return {"message": "Song created successfully."}


@app.post("/albums/")
def create_album(
    album_model: schemas.AlbumCreate,
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    CREATE A NEW ALBUM
    """
    album_data = album_model.model_dump()

    album_data = models.Album(
        album_name=album_data["album_name"],
        created_at=date.today(),
        author_id=current_author.author_id,
    )

    crud.create_album(db, album_data)

    return {"message": "Album created successfully."}


@app.post("/playlist-song/{playlist_id}/{song_id}")
def add_song_to_playlist(
    playlist_id: int,
    song_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    ADD SONG TO PLAYLIST
    """
    if crud.is_own_playlist(db, current_user.userid, playlist_id):
        crud.add_song_to_playlist(db, playlist_id, song_id)
        return {"message": "Song added to playlist."}
    else:
        raise HTTPException(
            status_code=403, detail="You cannot modify other user's playlist."
        )


# ? Add song to album
@app.post("/albums/{album_id}/{song_id}")
def add_song_to_album(
    album_id: int,
    song_id: int,
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    ADD SONG TO ALBUM
    """
    if crud.is_own_album(
        db, author_id=current_author.author_id, album_id=album_id
    ) and crud.is_own_song(db, author_id=current_author.author_id, song_id=song_id):
        crud.add_song_to_album(db, album_id, song_id)
    else:
        raise HTTPException(
            status_code=403, detail="Either album or song belongs to another author."
        )


# endregion

# region PUT requests

# endregion


# region DELETE requests
@app.delete("/songs/{song_id}")
def delete_song(
    song_id: int,
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    DELETE A SONG
    """
    if crud.is_own_song(db, author_id=current_author.author_id, song_id=song_id):
        crud.delete_song(db, song_id)
        return {"message": "Song deleted successfully."}
    else:
        raise HTTPException(
            status_code=403, detail="Cannot delete other author's song."
        )


@app.delete("/playlists/{playlist_id}")
def delete_playlist(
    playlist_id,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    DELETE A PLAYLIST
    """
    if crud.is_own_playlist(db, userid=current_user.userid, playlist_id=playlist_id):
        crud.delete_playlist(db, playlist_id)
        return {"message": "Playlist deleted successfully."}
    else:
        raise HTTPException(
            status_code=403, detail="Cannot delete other user's playlist."
        )


@app.delete("/playlist-song/{playlist_id}/{song_id}")
def remove_song_from_playlist(
    playlist_id: int,
    song_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    REMOVE A SONG FROM A PLAYLIST
    """
    if crud.is_own_playlist(db, userid=current_user.userid, playlist_id=playlist_id):
        crud.remove_song_from_playlist(db, playlist_id, song_id)
        return {"message": "Playlist deleted successfully."}
    else:
        raise HTTPException(
            status_code=403, detail="Cannot modify other user's playlist."
        )


@app.delete("/albums/{album_id}")
def delete_album(
    album_id: int,
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    DELETE AN ALBUM
    """
    if crud.is_own_album(db, author_id=current_author.author_id, album_id=album_id):
        crud.delete_album(db, album_id)
        return {"message": "Album deleted successfully."}
    else:
        raise HTTPException(
            status_code=403, detail="Cannot delete other author's album."
        )


@app.delete("/albums/{album_id}/{song_id}")
def remove_song_from_album(
    song_id: int,
    db: Session = Depends(get_db),
    current_author: models.Author = Depends(get_current_author),
):
    """
    REMOVE A SONG FROM AN ALBUM
    """
    if crud.may_remove_song_from_album(
        db, author_id=current_author.author_id, song_id=song_id
    ):
        crud.remove_song_from_album(db, song_id=song_id)
        return {"message": "Removed song from album."}
    else:
        raise HTTPException(
            status_code=403, detail="Either song or album belongs to another author."
        )


# endregion


## DEBUG
@app.get("/debug/playlists-songs", response_model=List[schemas.PlaylistSongDebug])
def read_playlists_songs_debug(db: Session = Depends(get_db)):
    """
    DEBUG ONLY: View all raw entries in the playlists_songs association table.
    """
    return crud.get_all_playlists_songs(db)
