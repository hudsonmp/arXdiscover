from flask import Flask, render_template, jsonify, request
from database import init_db, get_session, Lab, Person, Paper, Topic
from crawl import ResearcherCrawler
from vector_db import VectorDatabase
from datetime import datetime
import os

app = Flask(__name__)
engine = init_db()

# Initialize crawler and vector database
crawler = ResearcherCrawler()
vector_db = VectorDatabase()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/graph')
def get_graph():
    """Get the full network graph data"""
    session = get_session(engine)

    nodes = []
    edges = []

    # Add lab nodes
    labs = session.query(Lab).all()
    for lab in labs:
        nodes.append({
            'id': f'lab_{lab.id}',
            'label': lab.name,
            'type': 'lab',
            'group': 'lab',
            'title': f'{lab.name}<br>PI: {lab.pi_name or "N/A"}<br>{lab.institution or ""}',
            'data': {
                'id': lab.id,
                'name': lab.name,
                'pi_name': lab.pi_name,
                'institution': lab.institution,
                'website': lab.website,
                'notes': lab.notes
            }
        })

    # Add person nodes
    people = session.query(Person).all()
    for person in people:
        nodes.append({
            'id': f'person_{person.id}',
            'label': person.name,
            'type': 'person',
            'group': person.role or 'person',
            'title': f'{person.name}<br>{person.role or ""}<br>Status: {person.contact_status or "Not Contacted"}',
            'data': {
                'id': person.id,
                'name': person.name,
                'role': person.role,
                'website': person.website,
                'email': person.email,
                'notes': person.notes,
                'contact_status': person.contact_status,
                'outreach_notes': person.outreach_notes,
                'research_summary': person.research_summary
            }
        })

        # Add lab affiliation edge
        if person.lab_id:
            edges.append({
                'from': f'person_{person.id}',
                'to': f'lab_{person.lab_id}',
                'label': 'member of',
                'type': 'affiliation'
            })

        # Add advisor relationship edge
        if person.advisor_id:
            edges.append({
                'from': f'person_{person.id}',
                'to': f'person_{person.advisor_id}',
                'label': 'advised by',
                'type': 'advisor',
                'arrows': 'to'
            })

    # Add co-authorship edges
    papers = session.query(Paper).all()
    for paper in papers:
        if len(paper.authors) > 1:
            for i, author1 in enumerate(paper.authors):
                for author2 in paper.authors[i+1:]:
                    edges.append({
                        'from': f'person_{author1.id}',
                        'to': f'person_{author2.id}',
                        'label': 'co-author',
                        'type': 'coauthor',
                        'title': paper.title
                    })

    session.close()
    return jsonify({'nodes': nodes, 'edges': edges})

@app.route('/api/labs', methods=['GET', 'POST'])
def labs():
    session = get_session(engine)

    if request.method == 'POST':
        data = request.json
        lab = Lab(
            name=data['name'],
            pi_name=data.get('pi_name'),
            institution=data.get('institution'),
            website=data.get('website'),
            notes=data.get('notes')
        )
        session.add(lab)
        session.commit()
        result = {'id': lab.id, 'name': lab.name}
        session.close()
        return jsonify(result)

    labs = session.query(Lab).all()
    result = [{
        'id': lab.id,
        'name': lab.name,
        'pi_name': lab.pi_name,
        'institution': lab.institution,
        'website': lab.website,
        'notes': lab.notes
    } for lab in labs]
    session.close()
    return jsonify(result)

@app.route('/api/people', methods=['GET', 'POST'])
def people():
    session = get_session(engine)

    if request.method == 'POST':
        data = request.json
        person = Person(
            name=data['name'],
            role=data.get('role'),
            lab_id=data.get('lab_id'),
            advisor_id=data.get('advisor_id'),
            website=data.get('website'),
            email=data.get('email'),
            notes=data.get('notes'),
            contact_status=data.get('contact_status', 'Not Contacted')
        )
        session.add(person)
        session.commit()
        result = {'id': person.id, 'name': person.name}
        session.close()
        return jsonify(result)

    people = session.query(Person).all()
    result = [{
        'id': person.id,
        'name': person.name,
        'role': person.role,
        'lab_id': person.lab_id,
        'lab_name': person.lab.name if person.lab else None,
        'advisor_id': person.advisor_id,
        'website': person.website,
        'email': person.email,
        'contact_status': person.contact_status,
        'notes': person.notes,
        'outreach_notes': person.outreach_notes,
        'research_summary': person.research_summary
    } for person in people]
    session.close()
    return jsonify(result)

@app.route('/api/people/<int:person_id>', methods=['PUT'])
def update_person(person_id):
    session = get_session(engine)
    person = session.query(Person).get(person_id)

    if not person:
        session.close()
        return jsonify({'error': 'Person not found'}), 404

    data = request.json
    if 'contact_status' in data:
        person.contact_status = data['contact_status']
        if data['contact_status'] == 'Contacted' and not person.contact_date:
            person.contact_date = datetime.now()
        person.last_contact = datetime.now()
    if 'outreach_notes' in data:
        person.outreach_notes = data['outreach_notes']
    if 'notes' in data:
        person.notes = data['notes']

    session.commit()
    session.close()
    return jsonify({'success': True})

@app.route('/api/papers', methods=['GET', 'POST'])
def papers():
    session = get_session(engine)

    if request.method == 'POST':
        data = request.json
        paper = Paper(
            title=data['title'],
            arxiv_id=data.get('arxiv_id'),
            url=data.get('url'),
            year=data.get('year'),
            venue=data.get('venue'),
            notes=data.get('notes')
        )

        # Add authors
        if 'author_ids' in data:
            for author_id in data['author_ids']:
                author = session.query(Person).get(author_id)
                if author:
                    paper.authors.append(author)

        session.add(paper)
        session.commit()
        result = {'id': paper.id, 'title': paper.title}
        session.close()
        return jsonify(result)

    papers = session.query(Paper).all()
    result = [{
        'id': paper.id,
        'title': paper.title,
        'arxiv_id': paper.arxiv_id,
        'url': paper.url,
        'year': paper.year,
        'venue': paper.venue,
        'authors': [{'id': a.id, 'name': a.name} for a in paper.authors]
    } for paper in papers]
    session.close()
    return jsonify(result)

@app.route('/api/topics', methods=['GET', 'POST'])
def topics():
    session = get_session(engine)

    if request.method == 'POST':
        data = request.json
        topic = Topic(name=data['name'])
        session.add(topic)
        session.commit()
        result = {'id': topic.id, 'name': topic.name}
        session.close()
        return jsonify(result)

    topics = session.query(Topic).all()
    result = [{'id': t.id, 'name': t.name} for t in topics]
    session.close()
    return jsonify(result)

@app.route('/api/crawl/search', methods=['POST'])
def search_researcher():
    """Search for a researcher on Semantic Scholar"""
    data = request.json
    name = data.get('name')

    if not name:
        return jsonify({'error': 'Name is required'}), 400

    result = crawler.search_semantic_scholar(name)

    if result:
        papers = crawler.get_papers_by_author(result)
        return jsonify({
            'success': True,
            'researcher': {
                'name': result.get('name'),
                'authorId': result.get('authorId'),
                'affiliations': result.get('affiliations', []),
                'homepage': result.get('homepage'),
                'externalIds': result.get('externalIds', {})
            },
            'papers': papers
        })
    else:
        return jsonify({'success': False, 'error': 'Researcher not found'})

@app.route('/api/crawl/profile', methods=['POST'])
def crawl_profile():
    """Crawl a researcher's profile URL"""
    data = request.json
    url = data.get('url')

    if not url:
        return jsonify({'error': 'URL is required'}), 400

    result = crawler.crawl_profile(url)
    return jsonify(result)

@app.route('/api/crawl/quick-import', methods=['POST'])
def quick_import():
    """Quick import by researcher name using Semantic Scholar"""
    session = get_session(engine)
    data = request.json

    name = data.get('name')
    website_url = data.get('url')

    if not name:
        session.close()
        return jsonify({'error': 'Name required'}), 400

    # Search Semantic Scholar for 10 most recent papers
    ss_data = crawler.search_semantic_scholar(name, limit=10)
    if not ss_data:
        session.close()
        return jsonify({'error': f'Could not find "{name}" on Semantic Scholar'}), 404

    # Get papers
    all_papers = crawler.get_papers_by_author(ss_data)

    # Get email from personal website if provided
    email = None
    if website_url:
        try:
            profile_data = crawler.crawl_profile(website_url)
            email = profile_data.get('email')
        except:
            pass

    # Use Semantic Scholar homepage if no website provided
    if not website_url and 'homepage' in ss_data and ss_data['homepage']:
        website_url = ss_data['homepage']
        try:
            profile_data = crawler.crawl_profile(website_url)
            email = profile_data.get('email')
        except:
            pass

    # Generate research summary
    research_summary = crawler.generate_research_summary(name, all_papers, "")

    # Check for existing lab or create one
    lab_id = None
    affiliation = None
    if 'affiliations' in ss_data and ss_data['affiliations']:
        affiliation = ss_data['affiliations'][0]
        existing_lab = session.query(Lab).filter_by(institution=affiliation).first()
        if existing_lab:
            lab_id = existing_lab.id
        else:
            new_lab = Lab(name=affiliation, institution=affiliation)
            session.add(new_lab)
            session.flush()
            lab_id = new_lab.id

    # Infer role (default to PhD Student for Semantic Scholar)
    role = 'PhD Student'

    # Create person
    person = Person(
        name=ss_data['name'],
        role=role,
        lab_id=lab_id,
        website=website_url,
        email=email,
        contact_status='Not Contacted',
        research_summary=research_summary
    )

    session.add(person)
    session.flush()

    # Add all papers with co-author linking
    for paper_data in all_papers:
        existing = session.query(Paper).filter_by(title=paper_data['title']).first()
        if existing:
            if person not in existing.authors:
                existing.authors.append(person)
        else:
            paper = Paper(
                title=paper_data['title'],
                url=paper_data.get('url'),
                year=paper_data.get('year'),
                venue=paper_data.get('venue')
            )
            paper.authors.append(person)

            # Link co-authors if they exist in DB
            for author_name in paper_data.get('authors', [])[:10]:
                if author_name != person.name:
                    existing_author = session.query(Person).filter_by(name=author_name).first()
                    if existing_author:
                        paper.authors.append(existing_author)

            session.add(paper)

    session.commit()

    # Add to vector DB
    vector_db.add_person(
        person.id,
        person.name,
        person.role,
        affiliation,
        bio=research_summary
    )

    result = {
        'success': True,
        'person_id': person.id,
        'name': person.name,
        'role': role,
        'papers_added': len(all_papers),
        'lab': affiliation,
        'research_summary': research_summary,
        'email': email
    }

    session.close()
    return jsonify(result)

@app.route('/api/crawl/enrich', methods=['POST'])
def enrich_researcher():
    """
    Enrich researcher data from Semantic Scholar and optionally profile URL,
    then add to database
    """
    session = get_session(engine)
    data = request.json

    name = data.get('name')
    profile_url = data.get('profile_url')
    role = data.get('role', 'PhD Student')
    lab_id = data.get('lab_id')
    selected_papers = data.get('selected_papers', [])
    user_notes = data.get('notes', '')

    if not name:
        session.close()
        return jsonify({'error': 'Name is required'}), 400

    # Enrich data
    enriched = crawler.enrich_from_url(name, profile_url)

    if not enriched['success']:
        session.close()
        return jsonify({'error': 'Could not find researcher data'}), 404

    # Create person record
    person = Person(
        name=enriched['name'],
        role=role,
        lab_id=lab_id,
        website=enriched.get('homepage') or profile_url,
        email=enriched.get('email'),
        notes=user_notes,
        contact_status='Not Contacted'
    )

    # Add affiliation if available
    if 'affiliation' in enriched:
        # You could create/find a lab here if needed
        pass

    session.add(person)
    session.flush()  # Get person ID

    # Add selected papers
    for paper_data in selected_papers:
        # Check if paper already exists
        existing_paper = session.query(Paper).filter_by(
            title=paper_data['title']
        ).first()

        if existing_paper:
            # Just add the person as author if not already
            if person not in existing_paper.authors:
                existing_paper.authors.append(person)
        else:
            # Create new paper
            paper = Paper(
                title=paper_data['title'],
                url=paper_data.get('url'),
                year=paper_data.get('year'),
                venue=paper_data.get('venue'),
                arxiv_id=paper_data.get('arxiv_id')
            )
            paper.authors.append(person)

            # Add other co-authors if they exist in DB
            for author_name in paper_data.get('authors', []):
                if author_name != name:
                    existing_author = session.query(Person).filter_by(
                        name=author_name
                    ).first()
                    if existing_author:
                        paper.authors.append(existing_author)

            session.add(paper)

    session.commit()

    # Add to vector database
    vector_db.add_person(
        person.id,
        person.name,
        person.role,
        enriched.get('affiliation'),
        bio=enriched.get('profile_data', {}).get('content', '')[:500] if enriched.get('profile_data') else None
    )

    if user_notes:
        vector_db.add_note('person', person.id, user_notes)

    result = {
        'success': True,
        'person_id': person.id,
        'name': person.name,
        'papers_added': len(selected_papers)
    }

    session.close()
    return jsonify(result)

@app.route('/api/search/semantic', methods=['POST'])
def semantic_search():
    """Perform semantic search across the database"""
    data = request.json
    query = data.get('query')
    search_type = data.get('type', 'all')  # 'all', 'people', 'papers', 'notes'

    if not query:
        return jsonify({'error': 'Query is required'}), 400

    if search_type == 'all':
        results = vector_db.search_all(query)
    elif search_type == 'people':
        results = {'people': vector_db.search_people(query)}
    elif search_type == 'papers':
        results = {'papers': vector_db.search_papers(query)}
    elif search_type == 'notes':
        results = {'notes': vector_db.search_notes(query)}
    else:
        return jsonify({'error': 'Invalid search type'}), 400

    return jsonify(results)

if __name__ == '__main__':
    app.run(debug=True, port=5001)
