import json
import time
import logging
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

import configuration as cfg

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def build_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def login(driver):
    logger.info("Navigating to Meitav login page")
    driver.get(cfg.MEITAV_LOGIN_URL)
    wait = WebDriverWait(driver, 20)

    wait.until(EC.presence_of_element_located((By.ID, cfg.MEITAV_USERNAME_FIELD)))
    driver.find_element(By.ID, cfg.MEITAV_USERNAME_FIELD).send_keys(cfg.MEITAV_USERNAME)
    driver.find_element(By.ID, cfg.MEITAV_PASSWORD_FIELD).send_keys(cfg.MEITAV_PASSWORD)
    driver.find_element(By.ID, cfg.MEITAV_SUBMIT_BUTTON).click()

    wait.until(EC.url_changes(cfg.MEITAV_LOGIN_URL))
    logger.info("Login successful")
    time.sleep(2)


def scrape_portfolio(driver):
    logger.info("Navigating to portfolio page")
    driver.get(cfg.MEITAV_PORTFOLIO_URL)
    wait = WebDriverWait(driver, 20)

    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, cfg.MEITAV_HOLDINGS_TABLE_SELECTOR)))
    time.sleep(2)

    rows = driver.find_elements(By.CSS_SELECTOR, f"{cfg.MEITAV_HOLDINGS_TABLE_SELECTOR} tr")
    headers = [th.text.strip() for th in rows[0].find_elements(By.TAG_NAME, "th")] if rows else []

    holdings = []
    for row in rows[1:]:
        cells = row.find_elements(By.TAG_NAME, "td")
        if cells:
            record = {headers[i]: cells[i].text.strip() for i in range(min(len(headers), len(cells)))}
            holdings.append(record)

    logger.info(f"Scraped {len(holdings)} holdings")
    return holdings


def scrape_performance(driver):
    logger.info("Navigating to performance page")
    driver.get(cfg.MEITAV_PERFORMANCE_URL)
    wait = WebDriverWait(driver, 20)

    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, cfg.MEITAV_PERFORMANCE_TABLE_SELECTOR)))
    time.sleep(2)

    rows = driver.find_elements(By.CSS_SELECTOR, f"{cfg.MEITAV_PERFORMANCE_TABLE_SELECTOR} tr")
    headers = [th.text.strip() for th in rows[0].find_elements(By.TAG_NAME, "th")] if rows else []

    performance = []
    for row in rows[1:]:
        cells = row.find_elements(By.TAG_NAME, "td")
        if cells:
            record = {headers[i]: cells[i].text.strip() for i in range(min(len(headers), len(cells)))}
            performance.append(record)

    logger.info(f"Scraped {len(performance)} performance records")
    return performance


def save_to_json(data, output_path):
    with open(output_path, mode='w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    logger.info(f"Saved data to {output_path}")


def main():
    driver = build_driver()
    try:
        login(driver)

        holdings = scrape_portfolio(driver)
        performance = scrape_performance(driver)

        result = {
            "timestamp": datetime.utcnow().isoformat(),
            "portfolio": holdings,
            "performance": performance,
        }

        save_to_json(result, cfg.MEITAV_OUTPUT_JSON_PATH)
        logger.info("Meitav data extraction complete")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
