import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import pandas as pd


def setup_driver():
    """Set up Chrome driver with appropriate options"""
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--start-maximized")

    # chrome_options.add_argument('--headless')

    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver


def scrape_naukri_jobs(url):
    """Scrape job listings from Naukri.com"""
    driver = setup_driver()

    try:
        print("Navigating to URL...")
        driver.get(url)

        time.sleep(5)

        print("Scrolling to load all jobs...")
        last_height = driver.execute_script("return document.body.scrollHeight")
        scroll_attempts = 0

        while scroll_attempts < 5:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)

            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
            scroll_attempts += 1

        print("Waiting for job listings to load...")
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CLASS_NAME, "srp-jobtuple-wrapper"))
        )

        job_listings = driver.find_elements(By.CLASS_NAME, "srp-jobtuple-wrapper")
        print(f"Found {len(job_listings)} job listings")

        jobs_data = []

        for i, job in enumerate(job_listings):
            try:
                print(f"Processing job {i + 1}/{len(job_listings)}")

                job_html = driver.execute_script("return arguments[0].outerHTML;", job)
                job_soup = BeautifulSoup(job_html, "html.parser")

                title_elem = job_soup.find("a", class_="title")
                job_title = (
                    title_elem.get("title", "") if title_elem else "Not available"
                )
                job_link = title_elem.get("href", "") if title_elem else "Not available"

                company_elem = job_soup.find("a", class_="comp-name")
                company_name = (
                    company_elem.text.strip() if company_elem else "Not available"
                )

                rating_elem = job_soup.find("span", class_="main-2")
                rating = rating_elem.text.strip() if rating_elem else "Not available"

                exp_elem = job_soup.find("span", class_="expwdth")
                experience = exp_elem.text.strip() if exp_elem else "Not available"

                loc_elem = job_soup.find("span", class_="locWdth")
                location = loc_elem.text.strip() if loc_elem else "Not available"

                desc_elem = job_soup.find("span", class_="job-desc")
                description = desc_elem.text.strip() if desc_elem else "Not available"

                skill_elems = job_soup.find_all("li", class_="tag-li")
                skills = [skill.text.strip() for skill in skill_elems]
                skills_str = ", ".join(skills) if skills else "Not available"

                date_elem = job_soup.find("span", class_="job-post-day")
                post_date = date_elem.text.strip() if date_elem else "Not available"

                jobs_data.append(
                    {
                        "Job Title": job_title,
                        "Company": company_name,
                        "Rating": rating,
                        "Experience": experience,
                        "Location": location,
                        "Description": description,
                        "Skills": skills_str,
                        "Posted": post_date,
                        "Job Link": job_link,
                    }
                )

            except Exception as e:
                print(f"Error extracting job {i + 1}: {e}")
                continue

        df = pd.DataFrame(jobs_data)
        df.to_csv("naukri_frontend_jobs.csv", index=False, encoding="utf-8")

        print(
            f"Successfully scraped {len(jobs_data)} jobs. Data saved to naukri_frontend_jobs.csv"
        )
        return jobs_data

    except Exception as e:
        print(f"An error occurred: {e}")
        return []
    finally:
        driver.quit()



if __name__ == "__main__":
    url = "https://www.naukri.com/frontend-developer-jobs?k=frontend%20developer&nignbevent_src=jobsearchDeskGNB"
    jobs = scrape_naukri_jobs(url)

    if not jobs:
        print("No jobs were scraped. This could be due to:")
        print("1. Slow internet connection")
        print("2. Website structure changes")
        print("3. Anti-bot measures")
        print("4. Page not loading properly")
