"""
Add demo data to showcase the arXdiscover system
"""
from database import init_db, get_session, Lab, Person, Paper, Topic
from vector_db import VectorDatabase
from datetime import datetime

def add_demo_data():
    engine = init_db()
    session = get_session(engine)
    vector_db = VectorDatabase()

    # Clear existing data
    session.query(Paper).delete()
    session.query(Person).delete()
    session.query(Lab).delete()
    session.query(Topic).delete()
    session.commit()

    # Create labs
    print("Creating labs...")
    stanford_ai = Lab(
        name="Stanford AI Lab",
        pi_name="Fei-Fei Li",
        institution="Stanford University",
        website="https://ai.stanford.edu"
    )

    mit_csail = Lab(
        name="MIT CSAIL",
        pi_name="Various PIs",
        institution="Massachusetts Institute of Technology",
        website="https://www.csail.mit.edu"
    )

    session.add_all([stanford_ai, mit_csail])
    session.commit()

    # Create topics
    print("Creating topics...")
    topics_data = ["Computer Vision", "Natural Language Processing", "Robotics", "Machine Learning"]
    topics = {name: Topic(name=name) for name in topics_data}
    session.add_all(topics.values())
    session.commit()

    # Create people
    print("Creating researchers...")

    person1 = Person(
        name="Dr. Alice Chen",
        role="PhD Student",
        lab_id=stanford_ai.id,
        email="alice@stanford.edu",
        website="https://alice-chen.github.io",
        notes="Working on multimodal learning. Very responsive to emails.",
        contact_status="Responded"
    )
    person1.topics.append(topics["Computer Vision"])
    person1.topics.append(topics["Machine Learning"])

    person2 = Person(
        name="Dr. Bob Rodriguez",
        role="Postdoc",
        lab_id=stanford_ai.id,
        email="bob@stanford.edu",
        notes="Expert in vision-language models. Potential mentor.",
        contact_status="Contacted"
    )
    person2.topics.append(topics["Computer Vision"])
    person2.topics.append(topics["Natural Language Processing"])

    person3 = Person(
        name="Dr. Carol Zhang",
        role="PhD Student",
        lab_id=mit_csail.id,
        website="https://carolzhang.com",
        notes="Published at top conferences. Haven't reached out yet.",
        contact_status="Not Contacted"
    )
    person3.topics.append(topics["Robotics"])
    person3.topics.append(topics["Machine Learning"])

    person4 = Person(
        name="Dr. David Kim",
        role="Professor",
        lab_id=mit_csail.id,
        email="dkim@mit.edu",
        website="https://davidkim.mit.edu",
        notes="Taking new PhD students. Meeting scheduled for next week!",
        contact_status="Meeting Scheduled"
    )
    person4.topics.append(topics["Natural Language Processing"])

    # Set advisor relationships
    person1.advisor = person4
    person2.advisor = person4

    session.add_all([person1, person2, person3, person4])
    session.commit()

    # Create papers with co-authorships
    print("Creating papers...")

    paper1 = Paper(
        title="Vision Transformers for Image Recognition",
        url="https://arxiv.org/abs/2010.11929",
        arxiv_id="2010.11929",
        year=2024,
        venue="CVPR"
    )
    paper1.authors.extend([person1, person2])

    paper2 = Paper(
        title="Language Models for Code Generation",
        url="https://arxiv.org/abs/2107.03374",
        arxiv_id="2107.03374",
        year=2024,
        venue="NeurIPS"
    )
    paper2.authors.extend([person2, person4])

    paper3 = Paper(
        title="Robotic Manipulation with Reinforcement Learning",
        url="https://arxiv.org/abs/1812.08008",
        year=2023,
        venue="ICRA"
    )
    paper3.authors.extend([person3])

    paper4 = Paper(
        title="Multimodal Learning at Scale",
        url="https://arxiv.org/abs/2103.00020",
        year=2025,
        venue="ICML"
    )
    paper4.authors.extend([person1, person2, person3])

    session.add_all([paper1, paper2, paper3, paper4])
    session.commit()

    # Add to vector database
    print("Adding to vector database...")
    vector_db.add_person(
        person1.id,
        person1.name,
        person1.role,
        stanford_ai.institution,
        "Computer Vision, Machine Learning, Multimodal Learning",
        person1.notes
    )

    vector_db.add_person(
        person2.id,
        person2.name,
        person2.role,
        stanford_ai.institution,
        "Computer Vision, NLP, Vision-Language Models",
        person2.notes
    )

    vector_db.add_person(
        person3.id,
        person3.name,
        person3.role,
        mit_csail.institution,
        "Robotics, Machine Learning, Reinforcement Learning",
        person3.notes
    )

    vector_db.add_person(
        person4.id,
        person4.name,
        person4.role,
        mit_csail.institution,
        "Natural Language Processing, Code Generation",
        person4.notes
    )

    vector_db.add_paper(
        paper1.id,
        paper1.title,
        "Vision transformers applied to image recognition tasks",
        [a.name for a in paper1.authors],
        paper1.year,
        paper1.venue
    )

    session.close()
    print("\nDemo data added successfully!")
    print(f"\n{len([person1, person2, person3, person4])} researchers added")
    print(f"{len([paper1, paper2, paper3, paper4])} papers added")
    print(f"{len([stanford_ai, mit_csail])} labs added")
    print("\nAccess the app at: http://localhost:5001")

if __name__ == "__main__":
    add_demo_data()
