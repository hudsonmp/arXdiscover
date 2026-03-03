from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime

Base = declarative_base()

# Association tables for many-to-many relationships
paper_authors = Table('paper_authors', Base.metadata,
    Column('paper_id', Integer, ForeignKey('papers.id')),
    Column('person_id', Integer, ForeignKey('people.id'))
)

person_topics = Table('person_topics', Base.metadata,
    Column('person_id', Integer, ForeignKey('people.id')),
    Column('topic_id', Integer, ForeignKey('topics.id'))
)

lab_topics = Table('lab_topics', Base.metadata,
    Column('lab_id', Integer, ForeignKey('labs.id')),
    Column('topic_id', Integer, ForeignKey('topics.id'))
)

class Lab(Base):
    __tablename__ = 'labs'

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    pi_name = Column(String(200))
    institution = Column(String(200))
    website = Column(String(500))
    notes = Column(Text)

    people = relationship('Person', back_populates='lab')
    topics = relationship('Topic', secondary=lab_topics, back_populates='labs')

class Person(Base):
    __tablename__ = 'people'

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    role = Column(String(100))  # PhD Student, Postdoc, etc.
    lab_id = Column(Integer, ForeignKey('labs.id'))
    advisor_id = Column(Integer, ForeignKey('people.id'))
    website = Column(String(500))
    email = Column(String(200))
    notes = Column(Text)
    research_summary = Column(Text)  # AI-generated summary

    # Outreach tracking
    contact_status = Column(String(50))  # Not Contacted, Contacted, Responded, Meeting Scheduled
    contact_date = Column(DateTime)
    last_contact = Column(DateTime)
    outreach_notes = Column(Text)

    lab = relationship('Lab', back_populates='people')
    advisor = relationship('Person', remote_side=[id], backref='advisees')
    papers = relationship('Paper', secondary=paper_authors, back_populates='authors')
    topics = relationship('Topic', secondary=person_topics, back_populates='people')

class Paper(Base):
    __tablename__ = 'papers'

    id = Column(Integer, primary_key=True)
    title = Column(String(500), nullable=False)
    arxiv_id = Column(String(50))
    url = Column(String(500))
    year = Column(Integer)
    venue = Column(String(200))
    notes = Column(Text)

    authors = relationship('Person', secondary=paper_authors, back_populates='papers')

class Topic(Base):
    __tablename__ = 'topics'

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False, unique=True)

    people = relationship('Person', secondary=person_topics, back_populates='topics')
    labs = relationship('Lab', secondary=lab_topics, back_populates='topics')

def init_db(db_path='raship.db'):
    """Initialize the database"""
    engine = create_engine(f'sqlite:///{db_path}')
    Base.metadata.create_all(engine)
    return engine

def get_session(engine):
    """Get a database session"""
    Session = sessionmaker(bind=engine)
    return Session()
