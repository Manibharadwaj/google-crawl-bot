import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
import time
import json

URL = "https://smotvisa-alpha.vercel.app/"

def get_raw_html(url):
    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        return res.text
    except Exception as e:
        print(f"❌ Error fetching RAW HTML: {e}")
        return ""

def save_html(html, filename):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)

def get_rendered_html(url):
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            # Set a realistic user agent
            page.set_extra_http_headers({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"})
            
            start_time = time.time()
            page.goto(url, wait_until="networkidle")
            load_time = time.time() - start_time
            
            html = page.content()
            browser.close()
            return html, load_time
    except Exception as e:
        print(f"❌ Error fetching RENDERED HTML: {e}")
        return "", 0

def analyze_seo(html):
    if not html:
        return {}
        
    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.string.strip() if soup.title else "No title"
    
    description_tag = soup.find("meta", attrs={"name": "description"})
    description = description_tag["content"].strip() if description_tag and description_tag.get("content") else "No description"

    h1_tags = [h.get_text().strip() for h in soup.find_all("h1")]

    # Get clean text for word count
    for script_or_style in soup(["script", "style"]):
        script_or_style.decompose()
    
    text = soup.get_text()
    words = [w for w in text.split() if len(w) > 1]
    word_count = len(words)

    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        # Basic internal link detection (starts with / or the domain)
        if href.startswith("/") or "smotvisa" in href:
            links.append(href)

    return {
        "title": title,
        "description": description,
        "h1": h1_tags,
        "word_count": word_count,
        "links_found": len(links),
        "links": list(set(links))[:10] # Top 10 for preview
    }

def calculate_seo_score(analysis):
    score = 100
    issues = []
    
    if analysis.get("title") == "No title" or len(analysis.get("title", "")) < 10:
        score -= 20
        issues.append("Missing or too short Title tag")
        
    if analysis.get("description") == "No description":
        score -= 20
        issues.append("Missing Meta Description")
        
    h1_count = len(analysis.get("h1", []))
    if h1_count == 0:
        score -= 20
        issues.append("Missing H1 tag")
    elif h1_count > 1:
        score -= 10
        issues.append(f"Multiple H1 tags found ({h1_count}) - should only have one")
        
    if analysis.get("word_count", 0) < 300:
        score -= 10
        issues.append(f"Low word count ({analysis.get('word_count')}) - aim for 300+")
        
    return max(0, score), issues

def save_report(url, load_time, raw, rendered, score, issues):
    report = f"""# SEO Analysis Report for {url}
Generated on: {time.strftime("%Y-%m-%d %H:%M:%S")}

## 🚀 Performance
- **Page Load Time (Rendered):** {load_time:.2f}s

## 📊 Comparison Table
| Feature | RAW (Server-Side) | RENDERED (Client-Side) | Status |
| :--- | :--- | :--- | :--- |
| **Title** | {raw.get('title')} | {rendered.get('title')} | {'✅ Match' if raw.get('title') == rendered.get('title') else '❌ Mismatch'} |
| **Meta Description** | {raw.get('description')} | {rendered.get('description')} | {'✅ Match' if raw.get('description') == rendered.get('description') else '❌ Mismatch'} |
| **Word Count** | {raw.get('word_count')} | {rendered.get('word_count')} | {'✅ OK' if raw.get('word_count', 0) > 0 else '❌ Zero'} |
| **Internal Links** | {raw.get('links_found')} | {rendered.get('links_found')} | {'✅ OK' if raw.get('links_found', 0) > 0 else '❌ Zero'} |

## 🏷️ H1 Tags
### Raw (Server-Side)
{chr(10).join([f"- {h}" for h in raw.get('h1', [])]) if raw.get('h1') else 'None found'}

### Rendered (Client-Side)
{chr(10).join([f"- {h}" for h in rendered.get('h1', [])]) if rendered.get('h1') else 'None found'}

## 🤖 Googlebot Verdict
"""
    if raw.get('word_count', 0) == 0 and rendered.get('word_count', 0) > 0:
        report += "❌ **CRITICAL**: Page is 100% Client-Side Rendered. Google might struggle to index this initially.\n"
    elif raw.get('word_count', 0) < rendered.get('word_count', 0) * 0.5:
        report += "⚠️ **WARNING**: Significant content added via JS. Ensure critical SEO text is in RAW HTML.\n"
    else:
        report += "✅ **SUCCESS**: Content is well-represented in RAW HTML. Highly crawlable!\n"

    report += f"\n## 🔥 SEO Score: {score}/100\n"
    if issues:
        report += "### Issues to Fix:\n"
        for issue in issues:
            report += f"- {issue}\n"
    else:
        report += "- No major issues found! 🎉\n"

    with open("report.md", "w", encoding="utf-8") as f:
        f.write(report)

if __name__ == "__main__":
    print(f"Target URL: {URL}\n")
    
    print("🔍 Fetching RAW HTML (Server Side)...")
    raw_html = get_raw_html(URL)
    raw_analysis = analyze_seo(raw_html)
    
    print("⚡ Fetching RENDERED HTML (Client Side)...")
    rendered_html, load_time = get_rendered_html(URL)
    rendered_analysis = analyze_seo(rendered_html)
    
    print("\n" + "="*50)
    print("📊 SEO COMPARISON REPORT")
    print("="*50)
    
    print(f"\n[Page Load Timing]: {load_time:.2f}s")
    
    print("\n[Title Comparison]")
    print(f"  RAW:      {raw_analysis.get('title')}")
    print(f"  RENDERED: {rendered_analysis.get('title')}")
    
    print("\n[Meta Description]")
    print(f"  RAW:      {raw_analysis.get('description')}")
    print(f"  RENDERED: {rendered_analysis.get('description')}")
    
    print("\n[H1 Tags]")
    print(f"  RAW:      {raw_analysis.get('h1')}")
    print(f"  RENDERED: {rendered_analysis.get('h1')}")
    
    print("\n[Word Count]")
    print(f"  RAW:      {raw_analysis.get('word_count')}")
    print(f"  RENDERED: {rendered_analysis.get('word_count')}")
    
    print("\n[Internal Links]")
    print(f"  RAW:      {raw_analysis.get('links_found')}")
    print(f"  RENDERED: {rendered_analysis.get('links_found')}")
    
    # Verdict
    print("\n" + "="*50)
    print("🤖 GOOGLEBOT VERDICT")
    print("="*50)
    
    if raw_analysis.get('word_count', 0) == 0 and rendered_analysis.get('word_count', 0) > 0:
        print("❌ CRITICAL: Page is 100% Client-Side Rendered. Google might struggle to index this initially.")
    elif raw_analysis.get('word_count', 0) < rendered_analysis.get('word_count', 0) * 0.5:
        print("⚠️ WARNING: Significant content added via JS. Ensure critical SEO text is in RAW HTML.")
    else:
        print("✅ SUCCESS: Content is well-represented in RAW HTML. Highly crawlable!")

    score, issues = calculate_seo_score(rendered_analysis)
    print(f"\n🔥 SEO SCORE: {score}/100")
    if issues:
        print("Issues to fix:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("  - No major issues found! Keep it up.")
    save_html(raw_html, "raw.html")
    save_html(rendered_html, "rendered.html")
    save_report(URL, load_time, raw_analysis, rendered_analysis, score, issues)
    print(f"\n✅ RAW HTML saved to: raw.html")
    print(f"✅ RENDERED HTML saved to: rendered.html")
    print(f"✅ Analyis Report saved to: report.md")
    print("="*50 + "\n")
