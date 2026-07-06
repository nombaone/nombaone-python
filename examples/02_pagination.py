"""Pagination: every ``list()`` works three ways.

export NOMBAONE_API_KEY=nbo_sandbox_…
python examples/02_pagination.py
"""

import secrets

from nombaone import Nombaone

nombaone = Nombaone()
uid = secrets.token_hex(4)

# Seed a few customers so there is something to page through.
for i in range(5):
    nombaone.customers.create(email=f"page+{uid}-{i}@example.com", name=f"Customer {i}")

# 1) One page at a time.
page = nombaone.customers.list(limit=2)
print(f"page has {len(page.data)} items; has_more={page.pagination.has_more}")

# 2) Manual paging with the cursor threaded for you.
if page.has_next_page():
    second = page.next_page()
    print(f"second page has {len(second.data)} items")

# 3) Auto-iterate every item across every page.
count = 0
for _customer in nombaone.customers.list(limit=2):
    count += 1
    if count >= 5:  # stop early; the SDK would keep fetching pages
        break
print(f"auto-iterated {count} customers across pages")

nombaone.close()
