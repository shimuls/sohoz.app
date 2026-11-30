"""Free stock photo URLs for demo listings (Unsplash — free for commercial use).

License: https://unsplash.com/license
Attribution not required; photos are used for local demo seeding only.
"""

from __future__ import annotations

# Curated Unsplash CDN URLs (w=960 for listing cards / hero tiles)
STOCK_BY_SLUG: dict[str, str] = {
    "demo-galaxy-a15-used": (
        "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-redmi-note-13": (
        "https://images.unsplash.com/photo-1601784551446-20c9e07cdbdb"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-iphone-12-fair": (
        "https://images.unsplash.com/photo-1510557880182-3d4d3cba35a5"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-walton-fridge-new": (
        "https://images.unsplash.com/photo-1571175443880-49e1d25b2bc5"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-cotton-panjabi": (
        "https://images.unsplash.com/photo-1594938298603-c8148c4dae35"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-saree-jamdani": (
        "https://images.unsplash.com/photo-1610030469983-98e550d6193c"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-kids-sneakers": (
        "https://images.unsplash.com/photo-1542291026-7eec264c27ff"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-pressure-cooker": (
        "https://images.unsplash.com/photo-1556910103-1c02745aae4d"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-rice-cooker-used": (
        "https://images.unsplash.com/photo-1585515320310-259814833e62"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-bangla-novel-set": (
        "https://images.unsplash.com/photo-1512820790803-83ca734da794"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-yamaha-fzs": (
        "https://images.unsplash.com/photo-1558981403-c5f9899a28bc"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    "demo-earbuds-new": (
        "https://images.unsplash.com/photo-1590658268037-6bf12165a8df"
        "?auto=format&fit=crop&w=960&q=80"
    ),
    # leftover Stage-2 test listing
    "used-phone-c3b75d": (
        "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9"
        "?auto=format&fit=crop&w=960&q=80"
    ),
}

FALLBACK_PHONE = STOCK_BY_SLUG["demo-galaxy-a15-used"]
