# """
# Source Verification Service

# Purpose:
# ---------
# Verifies the existence of URLs, DOIs, and references.

# Author:
# VeritasAI
# """

# import re
# from typing import Dict

# import requests

# from models.extraction.reference import Reference
# from models.extraction.url import URL


# class SourceVerificationService:
#     """
#     Verifies whether extracted sources exist.
#     """

#     CROSSREF_API = "https://api.crossref.org/works/{}"

#     DOI_PATTERN = re.compile(
#         r"10\.\d{4,9}/[-._;()/:A-Z0-9]+",
#         re.IGNORECASE,
#     )

#     def __init__(
#         self,
#         timeout: int = 5,
#     ):
#         self.timeout = timeout

#     # ---------------------------------------------------------
#     # URL Verification
#     # ---------------------------------------------------------

#     def verify_url(
#         self,
#         url: URL,
#     ) -> Dict:

#         try:

#             response = requests.head(
#                 url.url,
#                 allow_redirects=True,
#                 timeout=self.timeout,
#             )

#             if response.status_code < 400:

#                 return {
#                     "exists": True,
#                     "score": 1.0,
#                     "status": response.status_code,
#                 }

#             return {
#                 "exists": False,
#                 "score": 0.0,
#                 "status": response.status_code,
#             }

#         except requests.Timeout:

#             return {
#                 "exists": False,
#                 "score": 0.5,
#                 "status": "timeout",
#             }

#         except Exception:

#             return {
#                 "exists": False,
#                 "score": 0.0,
#                 "status": "error",
#             }

#     # ---------------------------------------------------------
#     # DOI Verification
#     # ---------------------------------------------------------

#     def verify_doi(
#         self,
#         doi: str,
#     ) -> Dict:

#         try:

#             response = requests.get(
#                 self.CROSSREF_API.format(doi),
#                 timeout=self.timeout,
#             )

#             if response.status_code == 200:

#                 return {
#                     "exists": True,
#                     "score": 1.0,
#                 }

#             return {
#                 "exists": False,
#                 "score": 0.0,
#             }

#         except Exception:

#             return {
#                 "exists": False,
#                 "score": 0.0,
#             }

#     # ---------------------------------------------------------
#     # Reference Verification
#     # ---------------------------------------------------------

#     def verify_reference(
#         self,
#         reference: Reference,
#     ) -> Dict:

#         name = reference.name.strip()

#         if not name:

#             return {
#                 "exists": False,
#                 "score": 0.0,
#             }

#         # -------------------------------
#         # DOI
#         # -------------------------------

#         doi = self.DOI_PATTERN.search(name)

#         if doi:

#             return self.verify_doi(
#                 doi.group()
#             )

#         # -------------------------------
#         # URL inside reference
#         # -------------------------------

#         if name.startswith(
#             (
#                 "http://",
#                 "https://",
#             )
#         ):

#             dummy = URL(
#                 url=name,
#                 page_number=reference.page_number,
#                 start_char=reference.start_char,
#                 end_char=reference.end_char,
#                 scheme="https",
#             )

#             return self.verify_url(dummy)

#         # -------------------------------
#         # Placeholder for future search
#         # -------------------------------

#         return {

#             "exists": True,

#             "score": 0.5,

#             "status": "reference_found",

#         }
# """
# Improved Source Verification Service (hybrid online/offline)

# Features:
# - HEAD then GET fallback with browser User-Agent
# - CrossRef DOI verification
# - Offline heuristics when network fails
# """
# import re, requests
# from urllib.parse import urlparse

# class SourceVerificationService:
#     DOI_PATTERN=re.compile(r"10\.\d{4,9}/[-._;()/:A-Z0-9]+",re.I)
#     CROSSREF_API="https://api.crossref.org/works/{}"

#     def __init__(self,timeout=5):
#         self.timeout=timeout
#         self.headers={"User-Agent":"Mozilla/5.0 VeritasAI/1.0"}

#     def verify_url(self,url_obj):
#         # url = str(url_obj.url) if hasattr(url_obj, "url") else str(url_obj)
#         url = str(url_obj.url)
#         try:
#             r=requests.head(url,allow_redirects=True,timeout=self.timeout,headers=self.headers)
#             if r.status_code in (403,405,406):
#                 r=requests.get(url,allow_redirects=True,timeout=self.timeout,headers=self.headers,stream=True)
#             if r.status_code<400:
#                 return {"exists":True,"score":1.0,"status":r.status_code,"mode":"online"}
#             if r.status_code==404:
#                 return {"exists":False,"score":0.0,"status":404,"mode":"online"}
#             return self._offline_url(url,f"http_{r.status_code}")
#         except Exception as e:
#             return self._offline_url(url,str(e))

#     def _offline_url(self,url,reason):
#         url = str(url)

#         ok = urlparse(url)
#         valid=ok.scheme in ("http","https") and "." in ok.netloc
#         return {
#             "exists":valid,
#             "score":0.5 if valid else 0.0,
#             "status":"offline_heuristic",
#             "reason":reason,
#             "mode":"offline"
#         }

#     def verify_doi(self,doi):
#         try:
#             r=requests.get(self.CROSSREF_API.format(doi),timeout=self.timeout,headers=self.headers)
#             if r.status_code==200:
#                 return {"exists":True,"score":1.0,"status":"crossref","mode":"online"}
#         except Exception:
#             pass
#         matched = bool(self.DOI_PATTERN.fullmatch(doi))
#         return {"exists": matched, "score": 0.5 if matched else 0.0, "status": "offline_doi", "mode": "offline"}

#     def verify_reference(self,ref):
#         name=ref.name if hasattr(ref,"name") else str(ref)
#         m=self.DOI_PATTERN.search(name)
#         if m:
#             return self.verify_doi(m.group())
#         if name.startswith(("http://","https://")):
#             class U: pass
#             u=U();u.url=name
#             return self.verify_url(u)
#         words=name.split()
#         if len(words)>=3:
#             return {"exists":True,"score":0.5,"status":"offline_reference","mode":"offline"}
#         return {"exists":False,"score":0.0,"status":"invalid_reference","mode":"offline"}
"""Source Verification Service.

Purpose
-------
Verifies URLs, References and DOIs.

Strategy
--------
1. Try online verification
2. If online cannot determine the answer,
   use offline heuristics.
3. Cache every verification.

Author
------
VeritasAI
"""

import re
import socket
from urllib.parse import urlparse

import requests

from trust_pipeline.core.source_constants import KNOWN_ORGANIZATIONS
from trust_pipeline.models.extraction.reference import Reference
from trust_pipeline.models.extraction.url import URL
from trust_pipeline.services.nlp_service import NLPService


class SourceVerificationService:
    """Verifies URLs, references, and DOIs against online and offline sources."""

    CROSSREF_API = "https://api.crossref.org/works/{}"

    DOI_PATTERN = re.compile(
        r"10\.\d{4,9}/[-._;()/:A-Z0-9]+",
        re.IGNORECASE,
    )

    # KNOWN_ORGANIZATIONS = {

    #     "nasscom",

    #     "reserve bank of india",

    #     "rbi",

    #     "world economic forum",

    #     "world bank",

    #     "who",

    #     "world health organization",

    #     "unicef",

    #     "unesco",

    #     "gartner",

    #     "forrester",

    #     "idc",

    #     "deloitte",

    #     "deloitte insights",

    #     "mckinsey",

    #     "accenture",

    #     "google",

    #     "microsoft",

    #     "amazon",

    #     "ibm",

    #     "ieee",

    #     "acm",

    # }

    def __init__(
        self,
        timeout: int = 5,
    ) -> None:
        """Initialize the verification service with HTTP timeout and empty caches."""
        self.timeout = timeout

        self.headers = {"User-Agent": "Mozilla/5.0 VeritasAI"}

        self.url_cache = {}

        self.reference_cache = {}

        self.doi_cache = {}

        self.nlp = NLPService.get_model()

    # ----------------------------------------------------------
    # PUBLIC
    # ----------------------------------------------------------

    def verify_url(
        self,
        url: URL,
    ) -> dict:
        """Verify a URL exists and return an existence result dict."""
        url_text = str(url.url)

        if url_text in self.url_cache:
            return self.url_cache[url_text]

        result = self._verify_url_online(url_text)

        if result is None:
            result = self._verify_url_offline(url_text)

        self.url_cache[url_text] = result

        return result

    # ----------------------------------------------------------
    # ONLINE URL
    # ----------------------------------------------------------

    def _verify_url_online(
        self,
        url: str,
    ) -> dict | None:
        try:
            response = requests.head(
                url,
                timeout=self.timeout,
                allow_redirects=True,
                headers=self.headers,
            )

            code = response.status_code

            # -------------------------
            # Exists
            # -------------------------

            if code in (
                200,
                201,
                202,
                204,
                301,
                302,
                307,
                308,
                401,
                403,
            ):
                status = "verified_online" if code == 200 else "server_blocked" if code in (401, 403) else "redirect"

                return {
                    "exists": True,
                    "score": 1.0,
                    "status": status,
                    "http_status": code,
                    "mode": "online",
                }

            # -------------------------
            # Retry GET
            # -------------------------

            if code in (
                405,
                406,
            ):
                response = requests.get(
                    url,
                    timeout=self.timeout,
                    allow_redirects=True,
                    headers=self.headers,
                    stream=True,
                )

                code = response.status_code

                if code < 400:
                    return {
                        "exists": True,
                        "score": 1.0,
                        "status": "verified_online",
                        "http_status": code,
                        "mode": "online",
                    }

            # -------------------------
            # Definitely doesn't exist
            # -------------------------

            if code == 404:
                return {
                    "exists": False,
                    "score": 0.0,
                    "status": "not_found",
                    "http_status": 404,
                    "mode": "online",
                }

            # Unknown response

            return None

        except requests.Timeout:
            return {
                "exists": False,
                "score": 0.5,
                "status": "timeout",
                "mode": "offline",
            }

        except requests.exceptions.SSLError:
            return {
                "exists": False,
                "score": 0.5,
                "status": "ssl_error",
                "mode": "offline",
            }

        except requests.exceptions.ConnectionError:
            try:
                hostname = urlparse(url).hostname

                socket.gethostbyname(hostname)

                return None

            except Exception:
                return {
                    "exists": False,
                    "score": 0.0,
                    "status": "dns_error",
                    "mode": "online",
                }

        except Exception:
            return None
        # ----------------------------------------------------------

    # PUBLIC
    # REFERENCE VERIFICATION
    # ----------------------------------------------------------

    def verify_reference(
        self,
        reference: Reference,
    ) -> dict:
        """Verify a reference exists by DOI lookup or offline fallback."""
        reference_name = reference.name.strip()

        if reference_name in self.reference_cache:
            return self.reference_cache[reference_name]

        result = self._verify_reference_online(reference_name)

        if result is None:
            result = self._verify_reference_offline(reference_name)

        self.reference_cache[reference_name] = result

        return result

    # ----------------------------------------------------------
    # ONLINE REFERENCE
    # ----------------------------------------------------------

    def _verify_reference_online(
        self,
        reference: str,
    ) -> dict | None:
        """Currently we only verify DOI references online.

        Future:
        -------
        OpenAlex
        CrossRef title search
        Semantic Scholar
        """
        doi = self.DOI_PATTERN.search(reference)

        if doi:
            return self.verify_doi(doi.group())

        return None

    # ----------------------------------------------------------
    # OFFLINE REFERENCE
    # ----------------------------------------------------------

    def _verify_reference_offline(
        self,
        reference: str,
    ) -> dict:
        text = reference.strip()

        lower = text.lower()

        # ----------------------------------------
        # Known organisations
        # ----------------------------------------

        if lower in KNOWN_ORGANIZATIONS:
            return {
                "exists": True,
                "score": KNOWN_ORGANIZATIONS[lower],
                "status": "known_organization",
                "mode": "offline",
            }

        # ----------------------------------------
        # spaCy NER
        # ----------------------------------------

        doc = self.nlp(text)

        for entity in doc.ents:
            if entity.label_ == "ORG":
                return {
                    "exists": True,
                    "score": 0.75,
                    "status": "organization_detected",
                    "mode": "offline",
                }

        # ----------------------------------------
        # Looks like report/book
        # ----------------------------------------

        report_keywords = {
            "report",
            "study",
            "analysis",
            "survey",
            "review",
            "journal",
            "paper",
            "research",
            "publication",
            "insights",
            "whitepaper",
        }

        words = lower.split()

        if any(keyword in words for keyword in report_keywords):
            return {
                "exists": True,
                "score": 0.75,
                "status": "report_pattern",
                "mode": "offline",
            }

        # ----------------------------------------
        # Year present
        # ----------------------------------------

        if re.search(
            r"(19|20)\d{2}",
            text,
        ):
            return {
                "exists": True,
                "score": 0.60,
                "status": "year_detected",
                "mode": "offline",
            }

        # ----------------------------------------
        # Long title
        # ----------------------------------------

        if len(words) >= 3:
            return {
                "exists": True,
                "score": 0.50,
                "status": "heuristic_reference",
                "mode": "offline",
            }

        # ----------------------------------------
        # Invalid
        # ----------------------------------------

        return {
            "exists": False,
            "score": 0.0,
            "status": "invalid_reference",
            "mode": "offline",
        }
        # ----------------------------------------------------------

    # PUBLIC
    # DOI VERIFICATION
    # ----------------------------------------------------------

    def verify_doi(
        self,
        doi: str,
    ) -> dict:
        """Verify a DOI via CrossRef or offline pattern matching."""
        doi = doi.strip()

        if doi in self.doi_cache:
            return self.doi_cache[doi]

        result = self._verify_doi_online(doi)

        if result is None:
            result = self._verify_doi_offline(doi)

        self.doi_cache[doi] = result

        return result

    # ----------------------------------------------------------
    # ONLINE DOI
    # ----------------------------------------------------------

    def _verify_doi_online(
        self,
        doi: str,
    ) -> dict | None:
        try:
            response = requests.get(
                self.CROSSREF_API.format(doi),
                timeout=self.timeout,
                headers=self.headers,
            )

            if response.status_code == 200:
                return {
                    "exists": True,
                    "score": 1.0,
                    "status": "doi_verified",
                    "mode": "online",
                }

            if response.status_code == 404:
                return {
                    "exists": False,
                    "score": 0.0,
                    "status": "doi_not_found",
                    "mode": "online",
                }

            return None

        except Exception:
            return None

    # ----------------------------------------------------------
    # OFFLINE DOI
    # ----------------------------------------------------------

    def _verify_doi_offline(
        self,
        doi: str,
    ) -> dict:
        if self.DOI_PATTERN.fullmatch(doi):
            return {
                "exists": True,
                "score": 0.75,
                "status": "valid_doi_pattern",
                "mode": "offline",
            }

        return {
            "exists": False,
            "score": 0.0,
            "status": "invalid_doi",
            "mode": "offline",
        }

    # ----------------------------------------------------------
    # HELPERS
    # ----------------------------------------------------------

    @staticmethod
    def is_valid_url(
        url: str,
    ) -> bool:
        """Return True if the URL has a valid scheme and netloc."""
        try:
            parsed = urlparse(url)

            return bool(parsed.scheme and parsed.netloc)

        except Exception:
            return False

    @staticmethod
    def normalize_reference(
        text: str,
    ) -> str:
        """Normalize a reference string by collapsing whitespace and lowercasing."""
        return re.sub(
            r"\s+",
            " ",
            text.strip(),
        )
