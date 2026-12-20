"""Extraction résiliente des articles Sage KnowledgeBase vers le CSV brut."""

from __future__ import annotations

import csv
import logging
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import PROJECT_ROOT, RAW_ARTICLES_FILE, ensure_data_directories  # noqa: E402


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)
LOGGER = logging.getLogger(__name__)

OUTPUT_FILE = RAW_ARTICLES_FILE
DEBUG_DIR = PROJECT_ROOT / "data" / "logs" / "scraping_debug"
START_URL = os.getenv(
    "SAGE_START_URL",
    "https://fr-kb.sage.com/portal/ss/?querytext=r%C3%A9soudre&searchaliases=custom_fr_cent%3Bcustom_fr_centheberge&kbpage=1&tabid=2",
)
START_PAGE = int(os.getenv("SAGE_START_PAGE", "1"))
END_PAGE = int(os.getenv("SAGE_END_PAGE", "10"))
REQUEST_DELAY = float(os.getenv("SAGE_REQUEST_DELAY", "2.0"))
RESULTS_WAIT_SECONDS = float(os.getenv("SAGE_RESULTS_WAIT_SECONDS", "20"))
EMPTY_PAGE_RETRY_DELAY = float(os.getenv("SAGE_EMPTY_PAGE_RETRY_DELAY", "5"))
MAX_EMPTY_PAGES = int(os.getenv("SAGE_MAX_EMPTY_PAGES", "2"))
PAGE_LOAD_TIMEOUT = 40
ARTICLE_LINK_SELECTOR = 'a[href*="viewsolution.jsp"], a[href*="solutionid="]'
SCRAPED_COLUMNS = [
    "titre_liste",
    "titre_article",
    "url",
    "cause",
    "resolution",
    "contenu_complet",
    "page_source",
    "statut_scraping",
    "erreur_scraping",
    "date_scraping",
]
CSV_COLUMNS = SCRAPED_COLUMNS


def build_search_url(page_number: int) -> str:
    """Construit une URL en conservant les paramètres et en changeant ``kbpage``."""
    if page_number < 1:
        raise ValueError("page_number doit être supérieur ou égal à 1")
    parts = urlsplit(START_URL)
    parameters = dict(parse_qsl(parts.query, keep_blank_values=True))
    parameters["kbpage"] = str(page_number)
    url = urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(parameters), parts.fragment)
    )
    LOGGER.info("URL générée pour la page %s : %s", page_number, url)
    return url


def extract_solution_id(url: str) -> str:
    """Retourne l'identifiant Sage ``solutionid`` présent dans une URL."""
    parameters = parse_qsl(urlsplit(str(url).strip()).query, keep_blank_values=True)
    for key, value in parameters:
        if key.lower() == "solutionid":
            return value.strip()
    return ""


def normalize_url(url: str) -> str:
    """Normalise une URL pour comparaison sans retirer ses paramètres métier."""
    compact_url = re.sub(r"\s+", "", str(url))
    if not compact_url:
        return ""
    parts = urlsplit(compact_url)
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, "")
    )


def article_key(url: str) -> str:
    """Utilise solutionid comme clé, puis l'URL normalisée en repli."""
    solution_id = extract_solution_id(url)
    return f"solutionid:{solution_id.lower()}" if solution_id else f"url:{normalize_url(url)}"


def load_existing_data() -> list[dict[str, str]]:
    """Charge le CSV existant et complète à vide les colonnes plus récentes."""
    if not OUTPUT_FILE.exists() or OUTPUT_FILE.stat().st_size == 0:
        return []
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
        try:
            with OUTPUT_FILE.open("r", encoding=encoding, newline="") as file:
                reader = csv.DictReader(file)
                if not reader.fieldnames:
                    return []
                return [
                    {column: str(old_row.get(column) or "") for column in SCRAPED_COLUMNS}
                    for old_row in reader
                ]
        except (UnicodeDecodeError, csv.Error) as exc:
            last_error = exc
    raise RuntimeError(f"Impossible de lire le CSV existant : {last_error}")


def load_successful_keys(existing_data: list[dict[str, str]]) -> set[str]:
    """Construit les clés des articles déjà extraits avec succès."""
    keys: set[str] = set()
    for row in existing_data:
        status = row.get("statut_scraping", "").strip().lower()
        legacy_success = not status and bool(row.get("contenu_complet", "").strip())
        key = article_key(row.get("url", ""))
        if key not in {"url:", "solutionid:"} and (status == "succes" or legacy_success):
            keys.add(key)
    return keys


def load_successful_urls(existing_data: list[dict[str, str]]) -> set[str]:
    """Compatibilité : retourne également les URL normalisées réussies."""
    return {
        normalize_url(row.get("url", ""))
        for row in existing_data
        if normalize_url(row.get("url", ""))
        and (
            row.get("statut_scraping", "").strip().lower() == "succes"
            or (
                not row.get("statut_scraping", "").strip()
                and bool(row.get("contenu_complet", "").strip())
            )
        )
    }


def save_progress(data: list[dict[str, str]]) -> None:
    """Réécrit atomiquement le CSV complet en UTF-8 avec BOM."""
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = OUTPUT_FILE.with_suffix(OUTPUT_FILE.suffix + ".tmp")
    with temporary_file.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=SCRAPED_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(data)
    os.replace(temporary_file, OUTPUT_FILE)


def build_driver() -> webdriver.Chrome | webdriver.Remote:
    """Crée Chrome localement ou une session Selenium Remote dans Docker."""
    options = Options()
    options.page_load_strategy = "normal"
    if os.getenv("SCRAPING_HEADLESS", "false").lower() in {"1", "true", "yes"}:
        options.add_argument("--headless=new")
    for argument in (
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu",
        "--window-size=1920,1080",
        "--lang=fr-FR",
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    ):
        options.add_argument(argument)
    remote_url = os.getenv("SELENIUM_REMOTE_URL", "").strip()
    driver: webdriver.Chrome | webdriver.Remote
    driver = (
        webdriver.Remote(command_executor=remote_url, options=options)
        if remote_url
        else webdriver.Chrome(options=options)
    )
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    driver.set_script_timeout(30)
    driver.implicitly_wait(0)
    return driver


def dismiss_optional_overlays(driver: webdriver.Chrome | webdriver.Remote) -> None:
    """Ferme prudemment les bandeaux de consentement et modales connus."""
    labels = ("accepter", "tout accepter", "fermer", "continuer", "consent")
    selectors = (
        "button",
        '[role="button"]',
        'input[type="button"]',
        'input[type="submit"]',
    )
    for selector in selectors:
        for element in driver.find_elements(By.CSS_SELECTOR, selector):
            try:
                text = (element.text or element.get_attribute("value") or "").strip().lower()
                if element.is_displayed() and any(label in text for label in labels):
                    driver.execute_script("arguments[0].click();", element)
                    LOGGER.info("Overlay fermé : %s", text[:80])
                    return
            except (WebDriverException, AttributeError):
                continue


def wait_for_search_page(driver: webdriver.Chrome | webdriver.Remote) -> None:
    """Attend le DOM complet puis au moins un lien d'article Sage."""
    wait = WebDriverWait(driver, RESULTS_WAIT_SECONDS)
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
    wait.until(lambda current: current.execute_script("return document.readyState") == "complete")
    dismiss_optional_overlays(driver)
    wait.until(lambda current: len(current.find_elements(By.CSS_SELECTOR, ARTICLE_LINK_SELECTOR)) > 0)


def _safe_text(element) -> str:
    return re.sub(r"\s+", " ", (element.text or "").strip())


def extract_article_links(
    driver: webdriver.Chrome | webdriver.Remote,
    page_number: int,
) -> list[dict[str, str]]:
    """Extrait les articles d'après leur URL, sans filtrage lexical du titre."""
    all_anchors = driver.find_elements(By.TAG_NAME, "a")
    candidates = driver.find_elements(By.CSS_SELECTOR, ARTICLE_LINK_SELECTOR)
    retained: list[dict[str, str]] = []
    for link in candidates:
        href = (link.get_attribute("href") or "").strip()
        if not href or ("viewsolution.jsp" not in href.lower() and not extract_solution_id(href)):
            continue
        title = _safe_text(link) or (link.get_attribute("title") or "").strip()
        if not title:
            child_text = " ".join(
                _safe_text(child) for child in link.find_elements(By.CSS_SELECTOR, "*") if _safe_text(child)
            )
            title = re.sub(r"\s+", " ", child_text).strip()
        if not title:
            title = f"Article Sage {extract_solution_id(href)}".strip()
        retained.append(
            {"title_from_list": title, "url": href, "page_source": str(page_number)}
        )
    LOGGER.info(
        "Page %s : balises a=%s, candidats article=%s, liens retenus=%s",
        page_number,
        len(all_anchors),
        len(candidates),
        len(retained),
    )
    if retained:
        LOGGER.info("Exemples d'URL : %s", [item["url"] for item in retained[:3]])
    return retained


def collect_article_links(
    driver: webdriver.Chrome | webdriver.Remote,
    page_number: int,
) -> list[dict[str, str]]:
    """Alias conservé pour les appels et tests historiques."""
    return extract_article_links(driver, page_number)


def save_empty_page_diagnostic(
    driver: webdriver.Chrome | webdriver.Remote,
    page_number: int,
    attempt: int,
    requested_url: str,
) -> None:
    """Sauvegarde capture, HTML et métadonnées d'une page sans résultat."""
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    stem = DEBUG_DIR / f"page_{page_number}_attempt_{attempt}"
    screenshot_path = stem.with_suffix(".png")
    html_path = stem.with_suffix(".html")
    text_path = stem.with_suffix(".txt")
    body = ""
    try:
        body = driver.find_element(By.TAG_NAME, "body").text
    except WebDriverException:
        pass
    try:
        driver.save_screenshot(str(screenshot_path))
    except WebDriverException as exc:
        LOGGER.warning("Capture impossible : %s", exc)
    html_path.write_text(driver.page_source or "", encoding="utf-8")
    lowered = body.lower()
    indicators = [
        word
        for word in ("captcha", "access denied", "cookie", "consentement", "erreur", "connexion")
        if word in lowered
    ]
    report = (
        f"URL demandée : {requested_url}\n"
        f"URL réelle : {driver.current_url}\n"
        f"Titre : {driver.title}\n"
        f"Date UTC : {datetime.now(timezone.utc).isoformat()}\n"
        f"Nombre de liens HTML : {len(driver.find_elements(By.TAG_NAME, 'a'))}\n"
        f"Indicateurs : {', '.join(indicators) or 'aucun'}\n\n"
        f"Extrait du body :\n{body[:2000]}\n"
    )
    text_path.write_text(report, encoding="utf-8")
    LOGGER.warning("Diagnostics sauvegardés : %s, %s, %s", screenshot_path, html_path, text_path)


def collect_search_page_with_retry(
    driver: webdriver.Chrome | webdriver.Remote,
    page_number: int,
) -> list[dict[str, str]]:
    """Charge et contrôle deux fois une page avant de la déclarer vide."""
    url = build_search_url(page_number)
    for attempt in range(1, 3):
        try:
            LOGGER.info("Page %s, tentative %s/2 : ouverture de %s", page_number, attempt, url)
            if attempt == 1:
                driver.get(url)
            else:
                driver.refresh()
            WebDriverWait(driver, RESULTS_WAIT_SECONDS).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            LOGGER.info("URL réelle : %s | titre HTML : %s", driver.current_url, driver.title)
            wait_for_search_page(driver)
            links = extract_article_links(driver, page_number)
            if links:
                return links
        except (TimeoutException, WebDriverException) as exc:
            LOGGER.warning("Aucun résultat détecté page %s tentative %s/2 : %s", page_number, attempt, exc)
        save_empty_page_diagnostic(driver, page_number, attempt, url)
        if attempt < 2:
            LOGGER.info("Nouvelle tentative dans %.1f secondes", EMPTY_PAGE_RETRY_DELAY)
            time.sleep(EMPTY_PAGE_RETRY_DELAY)
    return []


def extract_section(text: str, headings: tuple[str, ...], end_headings: tuple[str, ...]) -> str:
    """Extrait sans invention une section délimitée par des titres de ligne."""
    repaired = re.sub(r"(?m)^([A-ZÀ-ÖØ-Þ])\s*\n\s*([a-zà-öø-ÿ])", r"\1\2", text)
    start_pattern = r"(?im)^\s*(?:" + "|".join(re.escape(h) for h in headings) + r")\s*:?\s*$"
    match = re.search(start_pattern, repaired)
    if not match:
        return ""
    section = repaired[match.end():]
    if end_headings:
        end_pattern = r"(?im)^\s*(?:" + "|".join(re.escape(h) for h in end_headings) + r")\s*:?\s*$"
        end_match = re.search(end_pattern, section)
        if end_match:
            section = section[:end_match.start()]
    return section.strip()


def _article_content(driver: webdriver.Chrome | webdriver.Remote) -> str:
    for selector in ("article#solutionContent", ".solution-content", "main", "body"):
        elements = driver.find_elements(By.CSS_SELECTOR, selector)
        for element in elements:
            text = element.text.strip()
            if text:
                return text
    return ""


def scrape_article(
    driver: webdriver.Chrome | webdriver.Remote,
    article_info: dict[str, str],
) -> dict[str, str]:
    """Extrait un article dans un onglet secondaire et restaure toujours la fenêtre."""
    article_url = article_info["url"]
    listed_title = article_info.get("title_from_list", "").strip()
    main_window = driver.current_window_handle
    secondary_window: str | None = None
    row = {
        "titre_liste": listed_title,
        "titre_article": listed_title,
        "url": article_url,
        "cause": "",
        "resolution": "",
        "contenu_complet": "",
        "page_source": article_info.get("page_source", ""),
        "statut_scraping": "echec",
        "erreur_scraping": "",
        "date_scraping": datetime.now(timezone.utc).isoformat(),
    }
    try:
        previous_handles = set(driver.window_handles)
        driver.execute_script("window.open(arguments[0], '_blank');", article_url)
        WebDriverWait(driver, 10).until(lambda current: len(current.window_handles) > len(previous_handles))
        secondary_window = next(handle for handle in driver.window_handles if handle not in previous_handles)
        driver.switch_to.window(secondary_window)
        WebDriverWait(driver, RESULTS_WAIT_SECONDS).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        WebDriverWait(driver, RESULTS_WAIT_SECONDS).until(
            lambda current: current.execute_script("return document.readyState") == "complete"
        )
        dismiss_optional_overlays(driver)
        heading = ""
        headings = driver.find_elements(By.TAG_NAME, "h1")
        if headings:
            heading = _safe_text(headings[0])
        title = heading or listed_title or driver.title.strip()
        content = _article_content(driver)
        cause = extract_section(
            content,
            ("Cause", "Causes", "Origine", "Explication"),
            ("Résolution", "Resolution", "Solution", "Procédure", "Étapes", "Etapes", "Correction", "Contournement"),
        )
        resolution = extract_section(
            content,
            ("Résolution", "Resolution", "Solution", "Procédure", "Étapes", "Etapes", "Correction", "Contournement"),
            ("Informations complémentaires", "Articles connexes", "Besoin d'aide", "Résumé", "RÉSUMÉ"),
        )
        row.update(
            {
                "titre_article": title,
                "cause": cause,
                "resolution": resolution,
                "contenu_complet": content,
                "statut_scraping": "succes" if article_url and title and content else "incomplet",
            }
        )
    except Exception as exc:
        row["statut_scraping"] = "echec"
        row["erreur_scraping"] = f"{type(exc).__name__}: {exc}"
        LOGGER.exception("Échec de l'article %s", article_url)
    finally:
        if secondary_window and secondary_window in driver.window_handles:
            try:
                driver.switch_to.window(secondary_window)
                driver.close()
            except WebDriverException as exc:
                LOGGER.warning("Impossible de fermer l'onglet secondaire : %s", exc)
        try:
            driver.switch_to.window(main_window)
        except WebDriverException as exc:
            LOGGER.warning("Impossible de revenir à la fenêtre principale : %s", exc)
    return row


def _store_row(data: list[dict[str, str]], row: dict[str, str]) -> None:
    """Met à jour une ancienne tentative non réussie ou ajoute une nouvelle ligne."""
    key = article_key(row["url"])
    for index, existing in enumerate(data):
        if article_key(existing.get("url", "")) == key and existing.get("statut_scraping") != "succes":
            data[index] = row
            return
    data.append(row)


def main() -> None:
    ensure_data_directories()
    remote_url = os.getenv("SELENIUM_REMOTE_URL", "").strip()
    LOGGER.info("PROJECT_ROOT : %s", PROJECT_ROOT)
    LOGGER.info("Fichier brut : %s", OUTPUT_FILE)
    LOGGER.info("Mode : %s", "Airflow/Remote" if remote_url else "local")
    LOGGER.info("SAGE_PROJECT_ROOT : %s", os.getenv("SAGE_PROJECT_ROOT", "<non définie>"))
    LOGGER.info("SELENIUM_REMOTE_URL : %s", remote_url or "<Chrome local>")
    LOGGER.info("Pages demandées : %s à %s", START_PAGE, END_PAGE)
    if START_PAGE > END_PAGE:
        raise SystemExit("SAGE_START_PAGE doit être inférieur ou égal à SAGE_END_PAGE")

    data = load_existing_data()
    initial_count = len(data)
    successful_keys = load_successful_keys(data)
    driver = build_driver()
    unique_links: list[dict[str, str]] = []
    skipped_count = new_count = 0
    try:
        collected: list[dict[str, str]] = []
        consecutive_empty_pages = 0
        for page_number in range(START_PAGE, END_PAGE + 1):
            links = collect_search_page_with_retry(driver, page_number)
            if links:
                collected.extend(links)
                consecutive_empty_pages = 0
                LOGGER.info("Page %s : %s liens trouvés", page_number, len(links))
            else:
                consecutive_empty_pages += 1
                LOGGER.warning(
                    "Page %s réellement vide (%s/%s)",
                    page_number,
                    consecutive_empty_pages,
                    MAX_EMPTY_PAGES,
                )
                if consecutive_empty_pages >= MAX_EMPTY_PAGES:
                    LOGGER.warning("Arrêt après %s pages vides consécutives", consecutive_empty_pages)
                    break
            if page_number < END_PAGE:
                time.sleep(REQUEST_DELAY)

        seen: set[str] = set()
        for item in collected:
            key = article_key(item["url"])
            if key not in seen and key not in {"url:", "solutionid:"}:
                seen.add(key)
                unique_links.append(item)
        LOGGER.info("Liens uniques collectés : %s", len(unique_links))

        for index, item in enumerate(unique_links, start=1):
            key = article_key(item["url"])
            if key in successful_keys:
                LOGGER.info("Déjà extrait : %s", extract_solution_id(item["url"]) or item["url"])
                skipped_count += 1
                continue
            LOGGER.info("Extraction article %s/%s : %s", index, len(unique_links), item["url"])
            row = scrape_article(driver, item)
            _store_row(data, row)
            save_progress(data)
            new_count += 1
            if row["statut_scraping"] == "succes":
                successful_keys.add(key)
            time.sleep(REQUEST_DELAY)
    finally:
        driver.quit()

    if not OUTPUT_FILE.is_file() or OUTPUT_FILE.stat().st_size == 0:
        raise RuntimeError(
            "Aucun article trouvé et aucun CSV brut existant exploitable. "
            f"Consultez les diagnostics dans {DEBUG_DIR}."
        )
    statuses = {status: 0 for status in ("succes", "incomplet", "echec")}
    for row in data:
        status = row.get("statut_scraping", "").strip().lower()
        if status in statuses:
            statuses[status] += 1
    if not unique_links and initial_count:
        LOGGER.warning("Aucun nouvel article trouvé ; le CSV existant est réutilisé.")
    LOGGER.info("=== Résumé du scraping ===")
    LOGGER.info("CSV : %s", OUTPUT_FILE.resolve())
    LOGGER.info("Lignes totales : %s", len(data))
    LOGGER.info("Succès=%s | incomplets=%s | échecs=%s", statuses["succes"], statuses["incomplet"], statuses["echec"])
    LOGGER.info("Nouveaux articles traités : %s", new_count)
    LOGGER.info("Articles déjà présents : %s", skipped_count)


if __name__ == "__main__":
    main()
