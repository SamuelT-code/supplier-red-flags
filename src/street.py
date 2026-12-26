"""A street of shops drawn in the page: one shop per company, with its shutter down where the company closed."""
import base64

import streamlit as st

from view import ROOT

css, js = ((ROOT / f"app_data/street.{kind}").read_text() for kind in ("css", "js"))
shops = base64.b64encode((ROOT / "app_data/shops.webp").read_bytes()).decode()
css += f".wrap {{ --shops: url(data:image/webp;base64,{shops}); }}"
mount = st.components.v2.component("street", html='<div class="wrap"><div class="root"></div></div>', css=css, js=js)


def street(rows, key, **options):
    """Several rows become a list to choose from, a single one is only drawn."""
    mount(data={"rows": rows, **options}, key=key)


def night():
    """The street at the top of the first page, ten shops with four of them shut."""
    picture = base64.b64encode((ROOT / "app_data/night.webp").read_bytes()).decode()
    st.html(f"<style>.night.night {{ background-image: url(data:image/webp;base64,{picture}); }}</style>")
    st.html('<div class="night" role="img" aria-label="Ten shophouses at night, four of them dark with their shutters down"></div>')
