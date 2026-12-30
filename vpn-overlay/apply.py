#!/usr/bin/env python3
"""Apply the VPN panel overlay to a checked-out 3x-ui tree."""

from __future__ import annotations

import os
import sys
from pathlib import Path


FORK_REPO = os.environ.get("FORK_REPO", "mahdi-arab/3x-ui")
UPSTREAM_URLS = (
    "https://raw.githubusercontent.com/MHSanaei/3x-ui",
    "https://api.github.com/repos/MHSanaei/3x-ui",
    "https://github.com/MHSanaei/3x-ui",
)
FORK_URLS = (
    f"https://raw.githubusercontent.com/{FORK_REPO}",
    f"https://api.github.com/repos/{FORK_REPO}",
    f"https://github.com/{FORK_REPO}",
)

RAW_LOOP = """\t\tfor _, sub := range subs {
\t\t\tresult.WriteString(sub)
\t\t\tresult.WriteString("\\n")
\t\t}"""

RAW_LOOP_PATCHED = """\t\tfor _, sub := range subs {
\t\t\t// Telegram proxy links are available on the HTML page only.
\t\t\tif strings.HasPrefix(sub, "tg://proxy?") {
\t\t\t\tcontinue
\t\t\t}
\t\t\tresult.WriteString(sub)
\t\t\tresult.WriteString("\\n")
\t\t}"""

JSON_FUNC = """func (s *SubJsonService) getConfig(subReq *SubService, inbound *model.Inbound, client model.Client, host string) []json_util.RawMessage {
\tvar newJsonArray []json_util.RawMessage"""

JSON_FUNC_PATCHED = """func (s *SubJsonService) getConfig(subReq *SubService, inbound *model.Inbound, client model.Client, host string) []json_util.RawMessage {
\t// MTProto has no Xray outbound. Its share link is only for Telegram.
\tif inbound.Protocol == model.MTProto {
\t\treturn nil
\t}
\tvar newJsonArray []json_util.RawMessage"""

TEST_OLD = """\tif !strings.Contains(string(decoded), "tg://proxy") {
\t\tt.Fatalf("decoded fallback lacks the Telegram proxy link: %s", decoded)
\t}"""

TEST_NEW = """\tif strings.Contains(string(decoded), "tg://proxy") {
\t\tt.Fatalf("decoded fallback contains the Telegram proxy link: %s", decoded)
\t}"""


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def read(path: Path) -> str:
    if not path.is_file():
        fail(f"missing {path}")
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text and old not in text:
        return text
    count = text.count(old)
    if count != 1:
        fail(f"{label}: expected one match, found {count}")
    return text.replace(old, new, 1)


SPONSOR_GET = """func (s *PanelService) GetSponsors() (*SponsorList, error) {
	raw, err := cachedSponsors()
	if err != nil {
		return nil, err
	}
	return activeSponsors(raw, sponsorNow()), nil
}"""

SPONSOR_GET_PATCHED = """func (s *PanelService) GetSponsors() (*SponsorList, error) {
	// This fork does not load or display upstream sponsors.
	return &SponsorList{Sponsors: []Sponsor{}}, nil
}"""

FRONTEND_REMOVALS = (
    (
        "frontend/src/pages/login/LoginPage.tsx",
        "import SponsorSlot from '@/components/sponsor/SponsorSlot';\n",
        "",
        "login sponsor import",
    ),
    (
        "frontend/src/pages/login/LoginPage.tsx",
        '                <SponsorSlot slot="login" variant="compact" className="login-sponsor" />\n',
        "",
        "login sponsor slot",
    ),
    (
        "frontend/src/pages/index/IndexPage.tsx",
        "import SponsorSlot from '@/components/sponsor/SponsorSlot';\n",
        "",
        "dashboard sponsor import",
    ),
    (
        "frontend/src/pages/index/IndexPage.tsx",
        "                  <SponsorSlot slot=\"dashboard\" />\n\n",
        "",
        "dashboard sponsor slot",
    ),
    (
        "frontend/src/routes/panelRoutes.tsx",
        "const SponsorsPage = lazy(() => import('@/pages/sponsors/SponsorsPage'));\n",
        "",
        "sponsors page import",
    ),
    (
        "frontend/src/routes/panelRoutes.tsx",
        "  { path: '/sponsors', titleKey: 'menu.sponsors', icon: CrownOutlined, component: SponsorsPage },\n",
        "",
        "sponsors route",
    ),
    (
        "frontend/src/layouts/AppSidebar.tsx",
        "              <DonateButton ariaLabel={t('menu.donate') || 'Donate'} />\n",
        "",
        "sidebar donate button",
    ),
    (
        "frontend/src/layouts/AppSidebar.tsx",
        "            <DonateButton ariaLabel={t('menu.donate') || 'Donate'} />\n",
        "",
        "drawer donate button",
    ),
    (
        "frontend/src/components/command-palette/CommandPalette.tsx",
        "  '/sponsors': ['sponsors', 'sponsor', 'partners'],\n",
        "",
        "sponsors command palette entry",
    ),
)


def remove_sponsors(root: Path) -> None:
    sponsor = root / "internal/web/service/panel/sponsor.go"
    text = read(sponsor)
    if SPONSOR_GET_PATCHED not in text:
        text = replace_once(text, SPONSOR_GET, SPONSOR_GET_PATCHED, "sponsor list")
    text = text.replace(
        'sponsorsURL     = "https://raw.githubusercontent.com/MHSanaei/sponsors/refs/heads/main/3X/sponsors.json"',
        'sponsorsURL     = ""',
    )
    text = text.replace(
        'sponsorLogoBase = "https://raw.githubusercontent.com/MHSanaei/sponsors/refs/heads/main/3X/logos/"',
        'sponsorLogoBase = ""',
    )
    if "raw.githubusercontent.com/MHSanaei/sponsors" in text:
        fail("sponsor.go still points at the upstream sponsor feed")
    if SPONSOR_GET_PATCHED not in text:
        fail("sponsor list was not disabled")
    write(sponsor, text)

    for relative, old, new, label in FRONTEND_REMOVALS:
        path = root / relative
        current = read(path)
        if old not in current:
            if new == "" and old.strip() not in current:
                continue
            fail(f"{label}: expected snippet is missing")
        write(path, current.replace(old, new, 1))

    leftovers = {
        "frontend/src/pages/login/LoginPage.tsx": "SponsorSlot",
        "frontend/src/pages/index/IndexPage.tsx": "SponsorSlot",
        "frontend/src/routes/panelRoutes.tsx": "/sponsors",
        "frontend/src/layouts/AppSidebar.tsx": "<DonateButton",
        "frontend/src/components/command-palette/CommandPalette.tsx": "'/sponsors'",
    }
    for relative, needle in leftovers.items():
        if needle in read(root / relative):
            fail(f"{relative} still contains {needle}")


def patch_urls(path: Path) -> None:
    text = read(path)
    for old, new in zip(UPSTREAM_URLS, FORK_URLS):
        text = text.replace(old, new)
    for old in UPSTREAM_URLS:
        if old in text:
            fail(f"{path}: official download URL remains: {old}")
    if FORK_REPO not in text:
        fail(f"{path}: fork repository URL was not applied")
    write(path, text)


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    controller = root / "internal/sub/controller.go"
    json_service = root / "internal/sub/json_service.go"
    controller_test = root / "internal/sub/controller_test.go"

    controller_text = read(controller)
    loon = "\t\tif loon {\n\t\t\tresult.WriteString(loonSubscription(subs))"
    filtered = """\t\tfiltered := make([]string, 0, len(subs))
\t\tfor _, sub := range subs {
\t\t\tif !strings.HasPrefix(sub, "tg://proxy?") {
\t\t\t\tfiltered = append(filtered, sub)
\t\t\t}
\t\t}
\t\tsubs = filtered
""" + loon
    # 3.13.5 moved rendering to a helper one indentation level up.
    if loon not in controller_text:
        loon = loon[1:].replace("\n\t", "\n")
        filtered = filtered[1:].replace("\n\t", "\n")
    if loon in controller_text:
        if filtered not in controller_text:
            write(controller, replace_once(controller_text, loon, filtered, "Loon subscription filter"))
    elif "strings.HasPrefix(sub, \"tg://proxy?\")" not in controller_text:
        controller_text = replace_once(controller_text, RAW_LOOP, RAW_LOOP_PATCHED, "raw subscription loop")
        write(controller, controller_text)
    elif RAW_LOOP_PATCHED not in controller_text:
        fail("raw subscription filter is present but does not match the overlay")

    json_text = read(json_service)
    if "inbound.Protocol == model.MTProto" not in json_text.split("func (s *SubJsonService) getConfig", 1)[-1][:400]:
        json_text = replace_once(json_text, JSON_FUNC, JSON_FUNC_PATCHED, "JSON subscription builder")
        write(json_service, json_text)
    elif JSON_FUNC_PATCHED not in json_text:
        fail("JSON MTProto filter is present but does not match the overlay")

    test_text = read(controller_test)
    if TEST_NEW not in test_text:
        test_text = replace_once(test_text, TEST_OLD, TEST_NEW, "raw fallback test")
        write(controller_test, test_text)

    manual = root / "internal/sub/sub_page_manual_import_test.go"
    if manual.exists():
        source = read(manual)
        anchor = '\t\t\tapp := requestSub(t, router, http.MethodGet, "/sub/"+subID, "device-one", "")'
        expected = """\t\t\t// Only HTML clients receive Telegram links.
\t\t\tvar vpnOnly []string
\t\t\tfor _, link := range wantApp {
\t\t\t\tif link != "tg://proxy" {
\t\t\t\t\tvpnOnly = append(vpnOnly, link)
\t\t\t\t}
\t\t\t}
\t\t\twantApp = vpnOnly
""" + anchor
        if expected not in source:
            write(manual, replace_once(source, anchor, expected, "app subscription expectations"))

    for relative in (
        "update.sh",
        "install.sh",
        "x-ui.sh",
        "internal/web/service/panel/panel.go",
    ):
        patch_urls(root / relative)

    remove_sponsors(root)

    print(f"overlay applied for {FORK_REPO}")


if __name__ == "__main__":
    main()
