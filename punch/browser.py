from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

URL = "http://128.110.13.61/Attendance/Intranet/Attendance/SingleLogin.asp"
SUCCESS_TEXT = "刷卡完成"
TIMEOUT = 10


def _chrome() -> webdriver.Chrome:
    # Edge is unusable here (DeveloperToolsAvailability policy); chromedriver is resolved by Selenium Manager
    options = webdriver.ChromeOptions()
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    # intranet site is plain http; keep Chrome from auto-upgrading to https
    options.add_argument("--disable-features=HttpsUpgrades,HttpsFirstBalancedModeAutoEnable")
    options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    return webdriver.Chrome(options=options)


def punch(user_id: str, password: str) -> bool:
    driver = _chrome()
    try:
        driver.implicitly_wait(TIMEOUT)
        driver.get(URL)
        driver.find_element(By.ID, "txtUserID").send_keys(user_id)
        driver.find_element(By.ID, "txtUserPwd").send_keys(password)
        driver.find_element(By.TAG_NAME, "button").click()
        try:
            WebDriverWait(driver, TIMEOUT).until(lambda d: SUCCESS_TEXT in d.page_source)
            return True
        except TimeoutException:
            return False
    finally:
        driver.quit()
