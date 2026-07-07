"""
conftest.py — makes the repo root importable during tests.

Its mere presence at the repo root causes pytest to add this directory to
sys.path, so tests can `from agents.classifier import classify` and
`from common import ...` without any install step. Zero-ceremony packaging.
"""
