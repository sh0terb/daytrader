#!/usr/bin/env python3
"""
NYS Citation Formatter (Tanbook & Bluebook)
Generates properly formatted legal citations according to the New York
Official Reports Style Manual (Tanbook) and the Bluebook.
"""

import re
import argparse
from typing import Optional, Dict

class CitationFormatter:
    """Formats NYS legal citations."""

    def __init__(self, primary_style: str = "tanbook"):
        self.primary_style = primary_style.lower()
        if self.primary_style not in ["tanbook", "bluebook"]:
            raise ValueError("Supported styles are 'tanbook' and 'bluebook'")

    def format_case(self,
                    party1: str,
                    party2: str,
                    citation: str,
                    court: Optional[str] = None,
                    year: Optional[str] = None,
                    style: Optional[str] = None) -> str:
        """
        Format a court case citation.
        Example Tanbook: People v Shaw (2026 NY Slip Op 00961 [Ct App 2026])
        Example Bluebook: People v. Shaw, 2026 NY Slip Op 00961 (N.Y. 2026)
        """
        style = (style or self.primary_style).lower()
        # Clean up party names (remove "v." or "v" from the ends if present)
        party1 = re.sub(r'\s+v\.?$', '', party1).strip()
        party2 = re.sub(r'^v\.?\s+', '', party2).strip()
        
        # Simple extraction if citation contains year (e.g. 2026 NY Slip Op 1234)
        extracted_year = ""
        if match := re.search(r'(19|20)\d{2}', citation):
            extracted_year = match.group(0)
        
        final_year = year or extracted_year

        if style == "tanbook":
            # Tanbook doesn't use periods in "v", AD, Dept, etc.
            name = f"{party1} v {party2}"
            if "Slip Op" in citation:
                court_abbrev = self._abbreviate_court_tanbook(court) if court else "Ct App"
                return f"{name} ({citation} [{court_abbrev} {final_year}])"
            else:
                return f"{name} ({citation})"

        elif style == "bluebook":
            # Bluebook uses periods
            name = f"{party1} v. {party2}"
            if "Slip Op" in citation:
                return f"{name}, {citation} (N.Y. {final_year})"
            else:
                return f"{name}, {citation}"
                
        return f"{party1} v {party2} ({citation})"

    def format_statute(self,
                       law_code: str,
                       section: str,
                       subsection: Optional[str] = None,
                       style: Optional[str] = None) -> str:
        """
        Format a NY statute citation.
        Example Tanbook: CPLR 3212 (b)
        Example Bluebook: N.Y. C.P.L.R. § 3212(b) (McKinney 2026)
        """
        style = (style or self.primary_style).lower()
        
        if style == "tanbook":
            # CPLR 3212 (b)
            base = f"{law_code.upper()} {section}"
            if subsection:
                base += f" ({subsection.strip('()')})"
            return base

        elif style == "bluebook":
            # N.Y. C.P.L.R. § 3212(b)
            abbrev = self._abbreviate_law_bluebook(law_code)
            base = f"{abbrev} § {section}"
            if subsection:
                base += f"({subsection.strip('()')})"
            return base
            
        return f"{law_code} {section}"

    def format_regulation(self,
                          title: str,
                          section: str,
                          style: Optional[str] = None) -> str:
        """
        Format NYCRR regulation citation.
        Example Tanbook: 22 NYCRR 202.70
        Example Bluebook: N.Y. Comp. Codes R. & Regs. tit. 22, § 202.70
        """
        style = (style or self.primary_style).lower()
        
        # Strip letters from title if they exist in weird datasets
        title_num = re.sub(r'[^0-9]', '', title) or title
        
        if style == "tanbook":
            return f"{title_num} NYCRR {section}"
        elif style == "bluebook":
             return f"N.Y. Comp. Codes R. & Regs. tit. {title_num}, § {section}"
             
        return f"{title_num} NYCRR {section}"

    def _abbreviate_court_tanbook(self, court: str) -> str:
        """Abbreviate court names for NY Tanbook parentheses."""
        c = court.lower()
        if "appeals" in c: return "Ct App"
        if "first" in c and "app" in c: return "1st Dept"
        if "second" in c and "app" in c: return "2d Dept"
        if "third" in c and "app" in c: return "3d Dept"
        if "fourth" in c and "app" in c: return "4th Dept"
        if "supreme" in c: return "Sup Ct"
        if "family" in c: return "Fam Ct"
        if "surrogate" in c: return "Sur Ct"
        if "claim" in c: return "Ct Cl"
        return court

    def _abbreviate_law_bluebook(self, code: str) -> str:
        """Convert standard NY abbreviations to Bluebook period-delimited style."""
        code = code.upper()
        # Some special cases
        if code == "CPLR": return "N.Y. C.P.L.R."
        if code == "CPL": return "N.Y. Crim. Proc. Law"
        if code == "PEN": return "N.Y. Penal Law"
        if code == "EPT": return "N.Y. Est. Powers & Trusts Law"
        if code == "RPP": return "N.Y. Real Prop. Law"
        if code == "JUD": return "N.Y. Jud. Law"
        if code == "LAB": return "N.Y. Lab. Law"
        if code == "GOL": return "N.Y. Gen. Oblig. Law"
        if code == "GBS": return "N.Y. Gen. Bus. Law"
        # Fallback
        return f"N.Y. {code}. Law"


def extract_citations_from_text(text: str) -> list[str]:
    """
    Very basic regex to pull potential case/statute citations from slip opinions.
    """
    citations = []
    
    # Slip Op pattern: 2026 NY Slip Op 12345
    slip_ops = re.findall(r'(\d{4}\s+NY\s+Slip\s+Op\s+\d{5})', text, re.I)
    citations.extend(slip_ops)
    
    # AD pattern: 123 AD2d 456
    ad_ops = re.findall(r'(\d+\s+A\.?D\.?(?:2d|3d|4th)?\s+\d+)', text, re.I)
    citations.extend(ad_ops)
    
    # Misc pattern: 12 Misc 3d 34
    misc_ops = re.findall(r'(\d+\s+Misc\.?\s+(?:2d|3d)?\s+\d+)', text, re.I)
    citations.extend(misc_ops)
    
    # NY Reports pattern: 12 NY3d 45
    ny_ops = re.findall(r'(\d+\s+N\.?Y\.?(?:2d|3d)?\s+\d+)', text, re.I)
    citations.extend(ny_ops)
    
    # CPLR / Statutes
    statutes = re.findall(r'([A-Z]{3,4}\s+\d+[a-z]?(?:\s*\([a-z]\))?)', text)
    # Filter junk
    statutes = [s for s in statutes if any(c in s for c in ["CPLR", "CPL", "PEN", "EPT", "RPL", "RPTL"])]
    citations.extend(statutes)

    return list(set(citations))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NYS Citation Formatter Tool")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        cf = CitationFormatter(primary_style="tanbook")
        
        print("--- TANBOOK ---")
        print(cf.format_case("People", "Shaw", "2026 NY Slip Op 00961", "Court of Appeals", "2026"))
        print(cf.format_statute("CPLR", "3212", "b"))
        print(cf.format_regulation("22", "202.70"))
        
        print("\n--- BLUEBOOK ---")
        print(cf.format_case("People", "Shaw", "2026 NY Slip Op 00961", "Court of Appeals", "2026", style="bluebook"))
        print(cf.format_statute("CPLR", "3212", "b", style="bluebook"))
        print(cf.format_regulation("22", "202.70", style="bluebook"))
        
        print("\n--- EXTRACTION ---")
        sample_text = "As held in Smith v Jones, 123 AD3d 456 (2d Dept 2015), under CPLR 3211(a)(7)."
        print(f"Text: {sample_text}")
        print(f"Found: {extract_citations_from_text(sample_text)}")
