# arXdiscover

A visual research network tracker for planning your Research Assistantship (RAship). Track labs, PhD students, papers, and their connections with interactive network visualization and semantic search.

## Features

- **Interactive Network Visualization**: See labs, researchers, and their connections in a dynamic graph
- **Smart Import**: Automatically import researcher data from Semantic Scholar
- **Web Crawling**: Extract email, LinkedIn, and affiliation from researcher websites using Firecrawl
- **Co-authorship Tracking**: Visualize collaboration networks
- **Outreach Management**: Track contact status and notes
- **Semantic Search**: Find researchers and papers using natural language queries (vector database)
- **Research Topic Clustering**: Organize by research interests

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. (Optional) Set up Firecrawl API key for web scraping:
   - Get an API key from [Firecrawl](https://firecrawl.dev)
   - Create a `.env` file:
   ```bash
   FIRECRAWL_API_KEY=your_api_key_here
   ```

   Note: The app works without Firecrawl, but you won't get automatic extraction of emails, LinkedIn, etc.

## Usage

1. Start the application:
```bash
python app.py
```

2. (Optional) Add demo data to see how it works:
```bash
python add_demo_data.py
```

3. Open your browser to `http://localhost:5001`

3. **Import a Researcher**:
   - Click "Import Researcher"
   - Enter their name (searches Semantic Scholar)
   - Optionally add their website URL (extracts contact info)
   - Select papers you're interested in
   - Add notes about why you're interested
   - Click "Import Selected"

4. **Manual Entry**:
   - Use "Add Lab", "Add Person", "Add Paper" for manual entry
   - Useful for researchers not on Semantic Scholar

5. **Explore Connections**:
   - Click nodes to see details
   - Filter by contact status, role, etc.
   - Search by name, topic, or keywords
   - Track who you've contacted

## How It Works

### Database Structure
- **SQLite Database**: Stores labs, people, papers, and relationships
- **Vector Database (ChromaDB)**: Enables semantic search across profiles and notes

### Smart Import Process
1. **Semantic Scholar**: Fetches researcher profile and papers
2. **Firecrawl** (optional): Extracts structured data from their website
   - Email addresses
   - LinkedIn profiles
   - GitHub accounts
   - Institutional affiliations
3. **Vector Embeddings**: Creates searchable representations of research interests
4. **Relationship Mapping**: Automatically links co-authors if they're in your database

### Network Visualization
- **Red boxes**: Labs/Research groups
- **Blue circles**: PhD Students
- **Purple circles**: Postdocs
- **Orange circles**: Professors
- **Gray circles**: Other researchers
- **Lines**: Connections (co-authorship, advisor relationships, lab membership)

## API Endpoints

### Research Management
- `GET /api/labs` - List all labs
- `POST /api/labs` - Create new lab
- `GET /api/people` - List all people
- `POST /api/people` - Create new person
- `PUT /api/people/<id>` - Update person (including contact status)
- `GET /api/papers` - List all papers
- `POST /api/papers` - Create new paper

### Smart Import
- `POST /api/crawl/search` - Search Semantic Scholar by name
- `POST /api/crawl/profile` - Crawl a profile URL
- `POST /api/crawl/enrich` - Full import workflow

### Semantic Search
- `POST /api/search/semantic` - Search using natural language

## Tips

- **Use Import**: Save time by importing from Semantic Scholar rather than manual entry
- **Add Notes**: The more notes you add, the better semantic search works
- **Track Outreach**: Update contact status as you reach out to track your progress
- **Filter Views**: Use filters to focus on specific groups (e.g., only show people you've contacted)
- **Explore Co-authors**: When you import someone, check their co-authors - they might lead you to other interesting researchers

## Data Files

- `raship.db` - SQLite database with all your data
- `chroma_db/` - Vector database for semantic search
- Both are created automatically on first run

## Technologies

- **Backend**: Flask, SQLAlchemy
- **Database**: SQLite + ChromaDB (vector DB)
- **AI/ML**: Sentence Transformers for embeddings
- **Visualization**: vis.js network graphs
- **Data Sources**: Semantic Scholar API, Firecrawl
