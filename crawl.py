import os
import requests
from firecrawl import FirecrawlApp
from anthropic import Anthropic
from typing import List, Dict, Optional
import re
from dotenv import load_dotenv

load_dotenv()

class ResearcherCrawler:
    def __init__(self, firecrawl_api_key: Optional[str] = None, anthropic_api_key: Optional[str] = None):
        """Initialize crawler with API keys"""
        self.firecrawl_api_key = firecrawl_api_key or os.getenv('FIRECRAWL_API_KEY')
        if self.firecrawl_api_key:
            self.firecrawl = FirecrawlApp(api_key=self.firecrawl_api_key)
            print(f"Firecrawl initialized")
        else:
            self.firecrawl = None
            print("Firecrawl not configured")

        self.anthropic_api_key = anthropic_api_key or os.getenv('ANTHROPIC_API_KEY')
        if self.anthropic_api_key:
            self.anthropic = Anthropic(api_key=self.anthropic_api_key)
            print(f"Anthropic initialized")
        else:
            self.anthropic = None

    def search_semantic_scholar(self, name: str, limit: int = 10) -> Optional[Dict]:
        """Search for a researcher on Semantic Scholar and get recent papers"""
        try:
            # Search for author by name
            search_url = f"https://api.semanticscholar.org/graph/v1/author/search?query={name}"
            response = requests.get(search_url)
            response.raise_for_status()

            data = response.json()
            if data.get('data') and len(data['data']) > 0:
                author = data['data'][0]  # Get top match
                author_id = author['authorId']

                # Get detailed author info with recent papers
                detail_url = f"https://api.semanticscholar.org/graph/v1/author/{author_id}?fields=name,papers.title,papers.year,papers.venue,papers.paperId,papers.url,papers.authors,papers.abstract,affiliations,externalIds,homepage"
                detail_response = requests.get(detail_url)
                detail_response.raise_for_status()

                author_data = detail_response.json()

                # Sort papers by year and get most recent
                if 'papers' in author_data and author_data['papers']:
                    papers = author_data['papers']
                    papers_with_year = [p for p in papers if p.get('year')]
                    papers_with_year.sort(key=lambda x: x.get('year', 0), reverse=True)
                    author_data['papers'] = papers_with_year[:limit]

                return author_data
            return None
        except Exception as e:
            print(f"Error searching Semantic Scholar: {e}")
            return None

    def get_papers_by_author(self, author_data: Dict) -> List[Dict]:
        """Extract papers from Semantic Scholar author data"""
        papers = []
        if 'papers' in author_data:
            for paper in author_data['papers']:
                papers.append({
                    'title': paper.get('title'),
                    'year': paper.get('year'),
                    'venue': paper.get('venue'),
                    'paperId': paper.get('paperId'),
                    'url': paper.get('url') or f"https://www.semanticscholar.org/paper/{paper.get('paperId')}",
                    'authors': [a.get('name') for a in paper.get('authors', [])],
                    'abstract': paper.get('abstract', '')
                })
        return papers

    def generate_research_summary(self, name: str, papers: List[Dict], profile_text: str = "") -> str:
        """Generate a research summary using Anthropic API"""
        if not self.anthropic:
            return ""

        try:
            # Prepare paper info
            paper_info = "\n".join([
                f"- {p['title']} ({p.get('year', 'N/A')}) - {p.get('abstract', 'No abstract')[:200]}"
                for p in papers[:5]
            ])

            prompt = f"""Based on the following information about {name}, write a concise 2-3 sentence summary of their research focus and recent work.

Recent Papers:
{paper_info}

Profile excerpt:
{profile_text[:500]}

Write a brief, factual summary highlighting their main research areas and contributions."""

            message = self.anthropic.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}]
            )

            return message.content[0].text.strip()

        except Exception as e:
            print(f"Error generating summary: {e}")
            return ""

    def crawl_google_scholar(self, url: str) -> Dict:
        """Crawl Google Scholar profile for papers and info"""
        if not self.firecrawl:
            return {'error': 'Firecrawl API key required'}

        try:
            print(f"📚 Scraping Google Scholar: {url}")
            result = self.firecrawl.scrape_url(url, params={'formats': ['markdown', 'html']})
            print(f"✓ Firecrawl returned data")

            markdown = result.get('markdown', '')
            html = result.get('html', '')
            metadata = result.get('metadata', {})

            # Extract name from multiple sources
            name = None
            import re

            # Try title tag first
            title_match = re.search(r'<title>([^-<]+)', html)
            if title_match:
                name = title_match.group(1).strip()
                name = name.replace('‪', '').replace('‬', '').replace('- Google Scholar', '').strip()
                # Remove "Google Scholar" if it's in the name
                if 'Google Scholar' not in name and len(name.split()) >= 2:
                    print(f"✓ Name from title: {name}")
                else:
                    name = None

            # Try h1 or prominent heading in markdown
            if not name:
                lines = markdown.split('\n')
                for line in lines[:20]:
                    line = line.strip()
                    # Look for name-like patterns at start
                    if len(line) > 5 and len(line) < 60:
                        words = line.split()
                        if 2 <= len(words) <= 4 and all(w[0].isupper() if w else False for w in words[:3]):
                            if not any(skip in line.lower() for skip in ['google', 'scholar', 'articles', 'cited', 'follow', 'verified']):
                                name = line
                                print(f"✓ Name from content: {name}")
                                break

            # Extract papers from markdown
            papers = []
            lines = markdown.split('\n')
            current_paper = None

            for i, line in enumerate(lines):
                line = line.strip()
                # Paper titles are usually longer and not metadata
                if len(line) > 20 and not line.startswith('http') and not any(x in line.lower() for x in ['cited by', 'view pdf', 'scholar.google', 'articles', 'follow']):
                    # Check if next lines have year/venue info
                    if i + 1 < len(lines):
                        next_line = lines[i + 1].strip()
                        # Look for year pattern
                        year_match = re.search(r'20\d{2}|19\d{2}', next_line)
                        if year_match or any(venue in next_line for venue in ['arxiv', 'conference', 'proceedings', 'journal']):
                            papers.append({
                                'title': line,
                                'year': int(year_match.group()) if year_match else None,
                                'info': next_line
                            })
                            if len(papers) >= 10:
                                break

            # Extract website link
            website = None
            website_match = re.search(r'Homepage[:\s]*<?(https?://[^\s>]+)', markdown)
            if not website_match:
                website_match = re.search(r'Website[:\s]*<?(https?://[^\s>]+)', markdown)
            if website_match:
                website = website_match.group(1)

            # Extract email from page
            email = self._extract_email(markdown)

            if not name:
                print(f"✗ Could not extract name from Google Scholar")
                print(f"Title extracted: {title_match.group(1) if title_match else 'None'}")
                print(f"First 500 chars of markdown: {markdown[:500]}")
                return {'error': 'Could not extract name from Google Scholar page'}

            print(f"✓ Extracted name: {name}")
            print(f"✓ Found {len(papers)} papers")
            print(f"✓ Website: {website or 'None'}")
            print(f"✓ Email: {email or 'None'}")

            return {
                'name': name,
                'papers': papers,
                'website': website,
                'email': email,
                'content': markdown
            }

        except Exception as e:
            print(f"✗ Error scraping Google Scholar: {e}")
            import traceback
            traceback.print_exc()
            return {'error': str(e)}

    def crawl_profile(self, url: str) -> Dict:
        """Crawl a researcher's website/profile with deep navigation"""
        try:
            if not self.firecrawl:
                return {'error': 'Firecrawl API key required. Add to .env file.'}

            # Main page scrape
            print(f"Scraping main page: {url}")
            result = self.firecrawl.scrape_url(url, params={'formats': ['markdown', 'html', 'links']})

            markdown = result.get('markdown', '')
            html = result.get('html', '')
            metadata = result.get('metadata', {})
            links = result.get('links', [])

            # Look for contact/about pages on same domain
            from urllib.parse import urlparse
            base_domain = urlparse(url).netloc

            contact_keywords = ['contact', 'about', 'cv', 'bio', 'profile']
            additional_pages = []

            for link in links[:20]:  # Limit to first 20 links
                if isinstance(link, str):
                    link_url = link
                else:
                    link_url = link.get('url', '') if isinstance(link, dict) else ''

                if link_url and urlparse(link_url).netloc == base_domain:
                    link_lower = link_url.lower()
                    if any(kw in link_lower for kw in contact_keywords):
                        additional_pages.append(link_url)

            # Scrape additional pages (limit to 2 to avoid hitting rate limits)
            print(f"Found {len(additional_pages)} additional pages to scrape")
            for page_url in additional_pages[:2]:
                try:
                    print(f"Scraping: {page_url}")
                    page_result = self.firecrawl.scrape_url(page_url, params={'formats': ['markdown']})
                    if page_result.get('markdown'):
                        markdown += '\n\n' + page_result['markdown']
                except Exception as e:
                    print(f"Failed to scrape {page_url}: {e}")

            info = {
                'url': url,
                'content': markdown,
                'raw_html': html,
                'metadata': metadata,
                'email': self._extract_email(markdown),
                'linkedin': self._extract_linkedin(html),
                'github': self._extract_github(html),
                'twitter': self._extract_twitter(html),
                'affiliation': self._extract_affiliation(markdown),
            }

            return info

        except Exception as e:
            print(f"Crawl error: {e}")
            return {'error': str(e)}

    def _extract_email(self, text: str) -> Optional[str]:
        """Extract email from text"""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        match = re.search(email_pattern, text)
        return match.group(0) if match else None

    def _extract_linkedin(self, text: str) -> Optional[str]:
        """Extract LinkedIn URL"""
        linkedin_pattern = r'https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+'
        match = re.search(linkedin_pattern, text)
        return match.group(0) if match else None

    def _extract_github(self, text: str) -> Optional[str]:
        """Extract GitHub URL"""
        github_pattern = r'https?://(?:www\.)?github\.com/[A-Za-z0-9_-]+'
        match = re.search(github_pattern, text)
        return match.group(0) if match else None

    def _extract_twitter(self, text: str) -> Optional[str]:
        """Extract Twitter/X URL"""
        twitter_pattern = r'https?://(?:www\.)?(?:twitter|x)\.com/[A-Za-z0-9_]+'
        match = re.search(twitter_pattern, text)
        return match.group(0) if match else None

    def _extract_affiliation(self, text: str) -> Optional[str]:
        """Try to extract affiliation/institution"""
        lines = text.split('\n')
        for line in lines:
            if any(keyword in line.lower() for keyword in ['university', 'institute', 'college', 'laboratory', 'lab at']):
                if len(line) < 200:
                    return line.strip()
        return None

    def _extract_name(self, text: str, url: str, metadata: Dict = None) -> Optional[str]:
        """Try to extract person's name from Firecrawl scraped content"""
        import re

        # Try metadata title first (from Firecrawl)
        if metadata and 'title' in metadata:
            title = metadata['title'].strip()
            for sep in ['|', '-', '—', '–', ':', '·']:
                if sep in title:
                    parts = title.split(sep)
                    for part in parts:
                        part = part.strip()
                        words = part.split()
                        if 2 <= len(words) <= 4 and len(part) < 50:
                            if all(w[0].isupper() for w in words if w and w[0].isalpha()):
                                if not any(skip in part.lower() for skip in ['home', 'page', 'website', 'lab', 'university', 'research', 'google', 'scholar', 'phd', 'student']):
                                    print(f"✓ Name from metadata: {part}")
                                    return part

        # Look for h1 in HTML
        h1_match = re.search(r'<h1[^>]*>([^<]+)</h1>', text, re.IGNORECASE)
        if h1_match:
            name = re.sub(r'<[^>]+>', '', h1_match.group(1)).strip()
            words = name.split()
            if 2 <= len(words) <= 4 and len(name) < 50:
                if not any(skip in name.lower() for skip in ['home', 'page', 'website', 'welcome', 'about']):
                    print(f"✓ Name from h1: {name}")
                    return name

        # Look in markdown - first heading or prominent text
        lines = text[:2000].split('\n')
        for line in lines:
            line = line.strip()

            # Skip empty or very short/long lines
            if len(line) < 5 or len(line) > 60:
                continue

            # Markdown heading
            if line.startswith('#'):
                line = line.lstrip('#').strip()

            words = line.split()
            if 2 <= len(words) <= 4:
                # Check if it's capitalized like a name
                if all(w[0].isupper() for w in words if w and len(w) > 1 and w[0].isalpha()):
                    # Exclude common non-name text
                    if not any(skip in line.lower() for skip in ['about', 'home', 'contact', 'research', 'publication', 'menu', 'skip', 'navigation', 'welcome', 'page', 'professor', 'department']):
                        print(f"✓ Name from content: {line}")
                        return line

        # Look for common profile patterns
        name_patterns = [
            r"I am ([A-Z][a-z]+ [A-Z][a-z]+)",
            r"I'm ([A-Z][a-z]+ [A-Z][a-z]+)",
            r"My name is ([A-Z][a-z]+ [A-Z][a-z]+)",
        ]
        for pattern in name_patterns:
            match = re.search(pattern, text)
            if match:
                name = match.group(1)
                print(f"✓ Name from pattern: {name}")
                return name

        print("✗ Could not extract name from scraped content")
        return None

    def _infer_role(self, text: str) -> str:
        """Infer role from profile text"""
        text_lower = text.lower()

        # Check for explicit role mentions
        if 'ph.d. student' in text_lower or 'phd student' in text_lower or 'doctoral student' in text_lower:
            return 'PhD Student'
        if 'postdoc' in text_lower or 'post-doc' in text_lower or 'postdoctoral' in text_lower:
            return 'Postdoc'
        if 'professor' in text_lower or 'faculty' in text_lower:
            if 'assistant professor' in text_lower:
                return 'Professor'
            elif 'associate professor' in text_lower:
                return 'Professor'
            else:
                return 'Professor'
        if 'research scientist' in text_lower or 'researcher' in text_lower:
            return 'Research Scientist'

        # Default to PhD Student (most common for RAship prospects)
        return 'PhD Student'

    def enrich_from_url(self, name: str, profile_url: Optional[str] = None) -> Dict:
        """
        Enrich researcher information from Semantic Scholar and optional profile URL

        Args:
            name: Researcher name
            profile_url: Optional personal website or profile URL

        Returns:
            Dict containing researcher info and papers
        """
        result = {
            'name': name,
            'papers': [],
            'semantic_scholar': None,
            'profile_data': None,
            'success': False
        }

        # Get Semantic Scholar data
        ss_data = self.search_semantic_scholar(name)
        if ss_data:
            result['semantic_scholar'] = ss_data
            result['papers'] = self.get_papers_by_author(ss_data)
            result['success'] = True

            # Extract additional info from Semantic Scholar
            if 'affiliations' in ss_data and ss_data['affiliations']:
                result['affiliation'] = ss_data['affiliations'][0]
            if 'homepage' in ss_data:
                result['homepage'] = ss_data['homepage']

        # If profile URL provided, crawl it
        if profile_url and self.firecrawl:
            profile_data = self.crawl_profile(profile_url)
            result['profile_data'] = profile_data

            # Merge extracted info
            if 'email' in profile_data and profile_data['email']:
                result['email'] = profile_data['email']
            if 'linkedin' in profile_data and profile_data['linkedin']:
                result['linkedin'] = profile_data['linkedin']
            if 'github' in profile_data and profile_data['github']:
                result['github'] = profile_data['github']
            if 'affiliation' in profile_data and profile_data['affiliation']:
                result['affiliation'] = profile_data.get('affiliation')

        return result
