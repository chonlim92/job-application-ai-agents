# Custom Scrapers

**Author: Chong Kiat Lim**

The app supports two ways to add your own job board scrapers: **CSS selector mode** (no coding required) and **Python script mode** (full control).

Both are configured via **File → Settings → Custom Sources**.

---

## CSS Selector Mode

This mode lets you scrape any job listing page by specifying CSS selectors for the key elements. No programming required.

### Setup

1. Open **File → Settings → Custom Sources**
2. Click **Add**
3. Fill in the form:

| Field | Description | Example |
|-------|-------------|---------|
| **Name** | A label for this source | `MyCompanyJobs` |
| **Base URL** | The root URL of the website | `https://jobs.example.com` |
| **Search URL Pattern** | Path appended to Base URL with `{keywords}` and `{location}` placeholders | `/search?q={keywords}&l={location}` |
| **Job List Selector** | CSS selector for each job card/row | `.job-listing` or `div.search-result` |
| **Title Selector** | CSS selector for the job title within a job card | `h2.title a` or `.job-title` |
| **Company Selector** | CSS selector for the company name | `.company-name` or `span.employer` |
| **Location Selector** | CSS selector for the location | `.location` or `span.job-location` |
| **Link Selector** | CSS selector for the link element (must have an `href` attribute) | `a.job-link` or `h2 a` |

### How It Works

1. The app builds the full URL: `{Base URL}{Search URL Pattern}` with your search terms substituted
2. It fetches the page with a standard browser User-Agent header
3. It finds all elements matching the **Job List** selector
4. For each element (up to 50 results), it extracts title, company, location, and link using the child selectors
5. Relative URLs (e.g., `/jobs/123`) are resolved against the Base URL

### Example: Scraping a Company Careers Page

```
Name:               Acme Corp
Base URL:           https://careers.acme.com
Search URL Pattern: /jobs?search={keywords}&location={location}
Job List Selector:  .job-card
Title Selector:     .job-card__title
Company Selector:   .job-card__dept
Location Selector:  .job-card__location
Link Selector:      a.job-card__link
```

### Limitations

- Only works on server-rendered pages (not JavaScript-heavy SPAs)
- No pagination support (only scrapes the first page)
- No authentication support
- Maximum 50 results per search

For more complex needs, use Python script mode.

---

## Python Script Mode

For full control, write a Python scraper that extends the `BaseScraper` abstract class.

### Setup

1. Create a `.py` file in the `user_scrapers/` directory (or anywhere on your filesystem)
2. In **File → Settings → Custom Sources**, click **Add**
3. Enter a name and fill in the **Advanced Mode** section with the path to your script
4. Click **Browse** to select the `.py` file

### Writing a Custom Scraper

Your script must define a class that inherits from `BaseScraper` and implements two things:

1. The `source_name` property
2. The `search()` method

#### Template

```python
"""
Custom scraper for Example Job Board.
Save this file to the user_scrapers/ directory.
"""
from services.scrapers.base_scraper import BaseScraper, JobResult


class ExampleScraper(BaseScraper):
    """Scraper for example.com job board."""

    @property
    def source_name(self) -> str:
        return "example_board"

    def search(self, keywords: str, location: str = "", **kwargs) -> list[JobResult]:
        """
        Search for jobs and return a list of JobResult objects.

        Args:
            keywords: Search terms (e.g., "machine learning engineer")
            location: Target location (e.g., "Singapore")
            **kwargs: May include 'proxy' (str) for proxy URL

        Returns:
            List of JobResult dataclass instances
        """
        import requests

        results = []

        # Your scraping logic here
        response = requests.get(
            "https://api.example.com/jobs",
            params={"q": keywords, "location": location},
            timeout=30,
        )
        data = response.json()

        for item in data.get("jobs", []):
            results.append(JobResult(
                title=item["title"],
                company=item.get("company", ""),
                location=item.get("location", location),
                country=item.get("country", ""),
                url=item["url"],
                description=item.get("description", ""),
                source=self.source_name,
                external_id=str(item.get("id", "")),
                salary_min=item.get("salary_min"),
                salary_max=item.get("salary_max"),
                salary_currency=item.get("currency", ""),
            ))

        return results
```

### JobResult Fields

| Field | Type | Description |
|-------|------|-------------|
| `title` | `str` | Job title (required) |
| `company` | `str` | Company name |
| `location` | `str` | City/region |
| `country` | `str` | Country name or code |
| `url` | `str` | Direct link to the job posting (required, used for deduplication) |
| `description` | `str` | Full job description text |
| `source` | `str` | Source identifier (your `source_name`) |
| `external_id` | `str` | External job ID from the source |
| `salary_min` | `float \| None` | Minimum salary |
| `salary_max` | `float \| None` | Maximum salary |
| `salary_currency` | `str` | Currency code (e.g., `"USD"`, `"SGD"`) |

### Advanced Example: Authenticated API Scraper

```python
"""
Scraper for a company's internal API that requires authentication.
"""
import os
import requests
from services.scrapers.base_scraper import BaseScraper, JobResult


class InternalAPIScraper(BaseScraper):

    @property
    def source_name(self) -> str:
        return "internal_api"

    def search(self, keywords: str, location: str = "", **kwargs) -> list[JobResult]:
        api_token = os.environ.get("INTERNAL_API_TOKEN", "")
        if not api_token:
            return []

        proxy = kwargs.get("proxy")
        proxies = {"https": proxy} if proxy else None

        headers = {
            "Authorization": f"Bearer {api_token}",
            "Accept": "application/json",
        }

        response = requests.get(
            "https://internal.company.com/api/v2/positions",
            headers=headers,
            params={
                "search": keywords,
                "location": location,
                "status": "open",
            },
            proxies=proxies,
            timeout=30,
        )
        response.raise_for_status()

        results = []
        for job in response.json().get("positions", []):
            results.append(JobResult(
                title=job["title"],
                company="Internal Company",
                location=job.get("office", location),
                country=job.get("country_code", ""),
                url=f"https://internal.company.com/jobs/{job['id']}",
                description=job.get("description", ""),
                source=self.source_name,
                external_id=str(job["id"]),
                salary_min=job.get("comp_min"),
                salary_max=job.get("comp_max"),
                salary_currency=job.get("currency", "USD"),
            ))

        return results
```

### Tips

- **Error handling**: Wrap your scraping logic in try/except. If your `search()` method raises an exception, the app logs it and continues with other scrapers.
- **Rate limiting**: Add `time.sleep()` between requests if scraping multiple pages.
- **Proxy support**: Access `kwargs.get("proxy")` to respect the user's proxy setting.
- **Imports**: You can import any package installed in the venv. The script is loaded dynamically at runtime.
- **Testing**: Run your scraper standalone first:

```python
if __name__ == "__main__":
    scraper = ExampleScraper()
    results = scraper.search("software engineer", "Singapore")
    for r in results:
        print(f"{r.title} at {r.company} — {r.url}")
```
