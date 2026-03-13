from sqlalchemy import Column, Integer, String, Date, ForeignKey, Table
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()

# -------------------------------------------------------------------
# ASSOCIATION TABLE
# -------------------------------------------------------------------
# We still need this to connect Playlists and Songs for the many-to-many link
# ? JH: ondelete="CASCADE" ensures that when a playlist or song is deleted, the corresponding records in this table is also deleted
playlists_songs = Table(
    "playlists_songs",
    Base.metadata,
    Column(
        "playlist_id", Integer, ForeignKey("playlists.playlist_id"), primary_key=True
    ),
    Column("song_id", Integer, ForeignKey("songs.song_id"), primary_key=True),
)

# -------------------------------------------------------------------
# MODELS
# -------------------------------------------------------------------


class User(Base):
    __tablename__ = "users"

    userid = Column(Integer, primary_key=True, index=True)
    user_name = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    date_joined = Column(Date)

    # NEW: Role management
    role = Column(String, default="user")  # Will be either "user" or "author"

    playlists = relationship("Playlist", back_populates="owner")
    # NEW: Link to the author profile
    author_profile = relationship("Author", back_populates="user", uselist=False)


class Playlist(Base):
    __tablename__ = "playlists"

    playlist_id = Column(Integer, primary_key=True, index=True)
    playlist_title = Column(String)
    created_at = Column(Date)

    # FOREIGN KEY: Points to users table
    userid = Column(Integer, ForeignKey("users.userid"))

    owner = relationship("User", back_populates="playlists")
    songs = relationship("Song", secondary=playlists_songs, back_populates="playlists")


class Author(Base):
    __tablename__ = "authors"

    author_id = Column(Integer, primary_key=True, index=True)
    author_name = Column(String)
    date_joined = Column(Date)

    # NEW: Foreign key linking to the User account that controls this profile
    user_id = Column(Integer, ForeignKey("users.userid"), unique=True)

    user = relationship("User", back_populates="author_profile")
    albums = relationship("Album", back_populates="author")
    songs = relationship("Song", back_populates="author")


class Album(Base):
    __tablename__ = "albums"

    album_id = Column(Integer, primary_key=True, index=True)
    album_name = Column(String)
    created_at = Column(Date)

    # FOREIGN KEY: Points to authors table
    author_id = Column(Integer, ForeignKey("authors.author_id"))

    author = relationship("Author", back_populates="albums")
    songs = relationship("Song", back_populates="album")


class Song(Base):
    __tablename__ = "songs"

    song_id = Column(Integer, primary_key=True, index=True)
    song_title = Column(String)
    created_at = Column(Date)

    # FOREIGN KEYS
    author_id = Column(Integer, ForeignKey("authors.author_id"))
    album_id = Column(
        Integer, ForeignKey("albums.album_id"), nullable=True
    )  # Nullable as requested

    author = relationship("Author", back_populates="songs")
    album = relationship("Album", back_populates="songs")
    playlists = relationship(
        "Playlist",
        secondary=playlists_songs,
        back_populates="songs",
    )
