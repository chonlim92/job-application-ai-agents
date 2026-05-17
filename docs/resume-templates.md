# Resume Management & Cover Letter Templates

**Author: Chong Kiat Lim**

## Resume Categories

Resumes are organized by category to match different job types. Each category has its own set of search keywords and can hold multiple resume versions.

### Default Categories

| Category | Description | Typical Roles |
|----------|-------------|---------------|
| Autonomous Driving | AD/ADAS, sensor fusion, path planning, simulation | AD Engineer, ADAS SWE, Simulation Engineer |
| AI/ML Applications | Machine learning, deep learning, NLP, computer vision | ML Engineer, AI Researcher, CV Engineer |
| Data Analytics/Science | Data engineering, analytics, BI, statistics | Data Scientist, Data Analyst, BI Developer |
| Geospatial/Map Data | GIS, mapping, HD maps, location intelligence | GIS Analyst, Map Engineer, Location Intelligence |

### Managing Categories

- **Add**: Click **+ Add Category** in the Resumes tab → enter a name and description
- **Delete**: Select a category → click **Delete**
- Categories are also used in the Search tab to auto-fill keywords
- Add search keywords per category in **Settings → Search**

### Importing Resumes

1. Go to the **Resumes** tab
2. Select a category
3. Click **📁 Import .docx/.pdf**
4. Select your resume file

The app:
- Copies the file to `data/resumes/`
- Extracts text using PyMuPDF (PDF) or python-docx (.docx)
- Stores the extracted text in the database for AI analysis
- Displays a preview on the right panel

### Setting a Default Resume

Each category can have one default resume (marked with ⭐). The default is auto-selected when generating cover letters for matching job categories.

Select a resume → click **Set as Default**.

---

## ATS Optimization

ATS (Applicant Tracking System) optimization ensures your resume passes automated screening software.

### How It Works

1. **Keyword extraction**: GPT-4o analyzes the job description and identifies ATS-critical keywords — technical skills, tools, certifications, methodologies, and domain terms.

2. **Resume optimization**: GPT-4o rewrites your resume to naturally incorporate the keywords while keeping all factual content unchanged. It will not invent new experiences or skills.

3. **Dual output**: The app produces two files:
   - `resume_original.docx/.pdf` — your imported resume, unchanged
   - `resume_ats_optimized.docx/.pdf` — the ATS-optimized version

4. **ATS score**: A 0–100 score evaluating the optimized resume.

### ATS Scoring Criteria

| Criterion | Max Points | Details |
|-----------|-----------|---------|
| Keyword coverage | 50 | Percentage of target keywords found in the text |
| Standard section headers | 20 | Presence of: Experience, Education, Skills, Summary, Projects, Certifications (5 pts each, max 20) |
| Appropriate length | 10 | 300–1,500 words = 10 pts; 200–2,000 words = 5 pts |
| Plain text format | 10 | Inherent bonus for text-based output (no tables/images) |
| Email present | 5 | Contains a valid email address |
| Phone present | 5 | Contains a phone number |

### ATS-Optimized Document Format

The generated `.docx` **clones fonts and sizes from your original resume**:
- Reads the source `.docx` to detect the most-used body font (e.g., Arial) and heading font (e.g., Arial Black)
- Applies the same font family and point sizes to the generated document
- Headers: Detected from markdown (`#`, `##`) or ALL CAPS lines, rendered as Word heading styles
- Bullet points: Lines starting with `-` or `•` rendered as Word bullet lists
- No tables, images, or complex formatting — pure text structure for ATS compatibility

Cover letters generated without a template also match your resume’s font family and size.

### Using ATS Optimization

1. Go to the **Resumes** tab
2. Select a resume and paste the target job description
3. Click **📝 Generate ATS Version**
4. The optimized files are saved and the ATS score is displayed

---

## Cover Letter Templates

### Default Template

If you don't provide a custom template, the app creates a cover letter with this structure:

```
[Date]

Dear Hiring Manager at [Company],

[Generated body paragraphs — 3-4 paragraphs, under 400 words]

Sincerely,
[Your Name]
```

The default uses Calibri 11pt font with standard alignment.

### Custom .docx Templates

Create a Word document with placeholder variables that get replaced during generation.

#### Available Placeholders

| Placeholder | Replaced With |
|-------------|---------------|
| `{{COMPANY_NAME}}` | Company name from the job posting |
| `{{POSITION}}` | Job title |
| `{{LOCATION}}` | Job location |
| `{{DATE}}` | Current date (e.g., "May 16, 2026") |
| `{{BODY}}` | The AI-generated cover letter body text |

#### Creating a Template

1. Create a `.docx` file in Word or any word processor
2. Design your letterhead, formatting, and layout
3. Insert the placeholder variables where you want dynamic content
4. Save the file

**Example template structure:**

```
[Your Name]
[Your Address]
[Your Phone] | [Your Email]

{{DATE}}

{{COMPANY_NAME}}
{{LOCATION}}

RE: Application for {{POSITION}}

Dear Hiring Manager,

{{BODY}}

Sincerely,
[Your Name]
```

#### Importing a Template

**Option A — Cover Letters tab:**
1. Go to the **Cover Letters** tab
2. In the Template dropdown, click **Import .docx**
3. Select your template file — it's copied to `data/templates/`
4. The template now appears in the dropdown for future use

**Option B — Manual placement:**
1. Copy your `.docx` template file directly into `data/templates/`
2. The template will appear in both the Cover Letters tab and the Pipeline tab dropdowns on next launch

> The Pipeline tab's template dropdown automatically loads all `.docx` files from `data/templates/`. If the folder is empty, only "Default (no template)" appears.

#### Formatting Tips

- **Placeholders can span multiple runs**: The app handles cases where Word splits a placeholder across formatting runs (e.g., `{{` in bold and `BODY}}` in normal text)
- **Preserve formatting**: The replacement preserves the formatting of the first run containing the placeholder
- **Keep it simple**: ATS systems prefer standard fonts (Calibri, Arial, Times New Roman) at 10–12pt

---

## Application Folder Structure

When you click **📁 Save to Application Folder** from the Cover Letters tab, the app creates a complete application package:

```
data/applications/
└── {Company Name}/
    └── {Position Title}_{Location}/
        ├── job_description.txt          # Full JD text
        ├── cover_letter.docx            # Generated cover letter
        ├── cover_letter.pdf             # PDF version
        ├── resume_original.docx         # Your original resume
        ├── resume_original.pdf          # PDF version
        ├── resume_ats_optimized.docx    # ATS-optimized resume
        └── resume_ats_optimized.pdf     # PDF version
```

### Folder Naming

- Company and position names are sanitized: special characters (`<>:"/\|?*`) are removed, names are truncated to 80 characters
- The folder is created under `data/applications/` relative to the project root
- Open any application folder directly from the Tracking tab via **📁 Open Application Folder**
