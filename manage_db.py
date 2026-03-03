#!/usr/bin/env python3
"""
Database management utility for arXdiscover
"""
import sys
from database import init_db, get_session, Lab, Person, Paper, Topic
from vector_db import VectorDatabase

def stats():
    """Show database statistics"""
    engine = init_db()
    session = get_session(engine)

    lab_count = session.query(Lab).count()
    person_count = session.query(Person).count()
    paper_count = session.query(Paper).count()
    topic_count = session.query(Topic).count()

    print("\n=== arXdiscover Database Statistics ===")
    print(f"Labs: {lab_count}")
    print(f"People: {person_count}")
    print(f"Papers: {paper_count}")
    print(f"Topics: {topic_count}")

    # Contact status breakdown
    print("\n=== Contact Status Breakdown ===")
    statuses = ['Not Contacted', 'Contacted', 'Responded', 'Meeting Scheduled']
    for status in statuses:
        count = session.query(Person).filter_by(contact_status=status).count()
        print(f"{status}: {count}")

    session.close()

def list_people():
    """List all people in the database"""
    engine = init_db()
    session = get_session(engine)

    people = session.query(Person).all()

    print(f"\n=== All People ({len(people)}) ===")
    for person in people:
        lab_name = person.lab.name if person.lab else "No lab"
        status = person.contact_status or "Not Contacted"
        print(f"{person.id}. {person.name} ({person.role}) - {lab_name} - Status: {status}")

    session.close()

def list_labs():
    """List all labs in the database"""
    engine = init_db()
    session = get_session(engine)

    labs = session.query(Lab).all()

    print(f"\n=== All Labs ({len(labs)}) ===")
    for lab in labs:
        member_count = len(lab.people)
        print(f"{lab.id}. {lab.name}")
        print(f"   PI: {lab.pi_name or 'N/A'}")
        print(f"   Institution: {lab.institution or 'N/A'}")
        print(f"   Members: {member_count}")
        if lab.people:
            for person in lab.people:
                print(f"     - {person.name} ({person.role})")
        print()

    session.close()

def list_papers():
    """List all papers in the database"""
    engine = init_db()
    session = get_session(engine)

    papers = session.query(Paper).all()

    print(f"\n=== All Papers ({len(papers)}) ===")
    for paper in papers:
        print(f"{paper.id}. {paper.title}")
        print(f"   Year: {paper.year or 'N/A'} | Venue: {paper.venue or 'N/A'}")
        if paper.authors:
            author_names = [a.name for a in paper.authors]
            print(f"   Authors: {', '.join(author_names)}")
        print()

    session.close()

def export_contacts():
    """Export contact information for outreach"""
    engine = init_db()
    session = get_session(engine)

    people = session.query(Person).filter(Person.email != None).all()

    print("\n=== Contact Information Export ===")
    print("Name,Email,Lab,Role,Status,Website")
    for person in people:
        lab_name = person.lab.name if person.lab else "N/A"
        print(f"{person.name},{person.email},{lab_name},{person.role or 'N/A'},{person.contact_status or 'Not Contacted'},{person.website or 'N/A'}")

    session.close()

def clear_all():
    """Clear all data from the database (use with caution!)"""
    response = input("Are you sure you want to delete ALL data? This cannot be undone! (yes/no): ")
    if response.lower() != 'yes':
        print("Cancelled.")
        return

    engine = init_db()
    session = get_session(engine)

    session.query(Paper).delete()
    session.query(Person).delete()
    session.query(Lab).delete()
    session.query(Topic).delete()
    session.commit()
    session.close()

    print("All data cleared.")

def help_text():
    """Show help text"""
    print("""
arXdiscover Database Management Tool

Usage: python manage_db.py <command>

Commands:
  stats         - Show database statistics
  list-people   - List all people
  list-labs     - List all labs
  list-papers   - List all papers
  export        - Export contact information as CSV
  clear         - Clear all data (WARNING: irreversible!)
  help          - Show this help message

Examples:
  python manage_db.py stats
  python manage_db.py list-people
  python manage_db.py export > contacts.csv
""")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        help_text()
        sys.exit(0)

    command = sys.argv[1].lower()

    commands = {
        'stats': stats,
        'list-people': list_people,
        'list-labs': list_labs,
        'list-papers': list_papers,
        'export': export_contacts,
        'clear': clear_all,
        'help': help_text
    }

    if command in commands:
        commands[command]()
    else:
        print(f"Unknown command: {command}")
        help_text()
