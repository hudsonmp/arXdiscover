# Quick Start Guide

## What You're Looking At

arXdiscover is now running at **http://localhost:5001** with demo data showing:
- 4 researchers (PhD students, postdocs, professor)
- 2 labs (Stanford AI Lab, MIT CSAIL)
- 4 papers showing collaboration networks
- Different contact statuses to track your outreach

## Key Features to Try

### 1. Visual Network Exploration
- **Drag nodes** to rearrange the visualization
- **Click on any person or lab** to see detailed information in the left panel
- **Hover over connections** to see what type of relationship it is
- The physics simulation will arrange nodes to minimize overlap

### 2. Import a Real Researcher

Click **"Import Researcher"** and try:
1. Enter a researcher's name (e.g., "Yann LeCun", "Andrew Ng")
2. Click "Search & Load Papers"
3. Select interesting papers from their publication list
4. Add notes about why you're interested
5. Click "Import Selected"

The system will:
- Fetch their papers from Semantic Scholar
- Create co-authorship links if any co-authors are already in your database
- If you add their website URL, it will try to extract email, LinkedIn, etc. (requires Firecrawl API key)

### 3. Track Your Outreach

Click on a researcher, then click **"Update Contact Status"** to cycle through:
- Not Contacted → Contacted → Responded → Meeting Scheduled

Each time you update, you can add notes about the interaction.

### 4. Search and Filter

**Search Box** (top left):
- Search by name, institution, or keywords in notes
- Results will be highlighted and zoomed into view

**Filters**:
- Toggle what you want to see (labs, people, types of connections)
- Filter by contact status to focus on who you need to reach out to

### 5. Manual Entry

Use the secondary buttons to manually add:
- **Labs** - Research groups or PI labs
- **People** - Researchers with custom fields
- **Papers** - Link existing people as co-authors

## Data Persistence

All data is saved to:
- `raship.db` - SQLite database (labs, people, papers, relationships)
- `chroma_db/` - Vector database for semantic search

Your data persists between sessions automatically!

## Semantic Search (Advanced)

The vector database enables semantic search. You can search for concepts like:
- "researchers working on vision-language models"
- "people interested in robotics applications"
- "papers about reinforcement learning"

To use semantic search, you'll need to implement the search UI or use the API directly:

```bash
curl -X POST http://localhost:5001/api/search/semantic \
  -H "Content-Type: application/json" \
  -d '{"query": "computer vision research", "type": "people"}'
```

## Firecrawl Setup (Optional)

To enable automatic extraction of emails, LinkedIn profiles, etc.:

1. Get a free API key from https://firecrawl.dev
2. Create a `.env` file:
   ```
   FIRECRAWL_API_KEY=your_key_here
   ```
3. Restart the app

Without Firecrawl, you can still import from Semantic Scholar - you just won't get the automatic contact info extraction.

## Tips for Best Results

1. **Start with key researchers** you want to work with
2. **Import their recent papers** to see collaboration networks
3. **Add detailed notes** about what interests you - this improves semantic search
4. **Update contact status** as you reach out to track your progress
5. **Use filters** to focus on actionable items (e.g., "Not Contacted" researchers at labs you're interested in)

## Network Visualization Colors

- **Red boxes** = Labs/Research Groups
- **Blue circles** = PhD Students
- **Purple circles** = Postdocs
- **Orange circles** = Professors
- **Gray circles** = Other roles

## Need Help?

- Check `README.md` for full documentation
- API endpoints are documented in the README
- Data is in `raship.db` (can be opened with any SQLite browser)

Enjoy planning your RAship! 🎓
