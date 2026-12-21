import pytest

from app.tools.parsers.scanners import (
    fingerprint_technologies,
    parse_line_domains,
    parse_masscan_json,
    parse_nikto_output,
    parse_nmap_xml,
    parse_nuclei_jsonl,
    parse_testssl_json,
)


def test_parse_nmap_xml_and_reject_entity():
    sample = """<?xml version="1.0"?>
    <nmaprun>
      <host>
        <status state="up"/>
        <address addr="203.0.113.10" addrtype="ipv4"/>
        <hostnames><hostname name="app.example.com"/></hostnames>
        <ports>
          <port protocol="tcp" portid="443">
            <state state="open"/>
            <service name="https" product="nginx" version="1.25.0"/>
          </port>
        </ports>
      </host>
    </nmaprun>"""
    parsed = parse_nmap_xml(sample)
    assert len(parsed["services"]) == 1
    assert parsed["services"][0]["port"] == 443
    assert parsed["services"][0]["product"] == "nginx"

    with pytest.raises(ValueError):
        parse_nmap_xml('<!DOCTYPE foo [<!ENTITY xxe "bad">]><nmaprun/>')


def test_other_scanner_parsers_and_fingerprinting():
    mc = parse_masscan_json('[{"ip":"203.0.113.5","ports":[{"port":80,"proto":"tcp","status":"open"}]}]')
    assert mc["services"][0]["port"] == 80

    nk = parse_nikto_output("+ Target IP: 203.0.113.5\n+ /robots.txt retrieved\n")
    assert nk["findings"][0]["msg"] == "/robots.txt retrieved"

    nu = parse_nuclei_jsonl('{"template-id":"hsts-missing","matched-at":"https://a.test","info":{"name":"Missing HSTS","severity":"low"}}')
    assert nu["findings"][0]["template_id"] == "hsts-missing"

    subs = parse_line_domains("api.example.com\napi.example.com\nnot a domain\nwww.example.com")
    assert subs["subdomains"] == ["api.example.com", "www.example.com"]

    ts = parse_testssl_json('[{"id":"TLS1","severity":"MEDIUM","finding":"offered"},{"id":"ok","severity":"OK","finding":"good"}]')
    assert len(ts["issues"]) == 1

    techs = fingerprint_technologies(
        {"Server": "nginx/1.24.0", "X-Powered-By": "Next.js"},
        "<html><script id='__NEXT_DATA__'>{}</script></html>",
        ["PHPSESSID=abc"],
    )
    names = {t["name"] for t in techs}
    assert {"Nginx", "Next.js", "PHP"}.issubset(names)
