"""Testlerin ortak hazirligi: model/ ve app/ klasorlerini Python'un bulabilecegi yere ekler."""
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "model"), str(KOK / "app")]
