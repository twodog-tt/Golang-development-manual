"""Exercise the public production site in Chromium after a deployment."""
import argparse
import json
from pathlib import Path
import re
import yaml
from playwright.sync_api import sync_playwright, expect

ARTICLE = "/topics/18-web3-payments-stablecoin/S-PAY-07-postgresql-double-entry-ledger-lab/"
OUTBOX = "/topics/middleware/distributed/S-DIST-06-outbox-inbox-fault-lab/"
CONTRACT_MODULE = "/topics/13-solidity-contracts/"
JAVA_MODULE = "/topics/23-java-production-engineering/"


def check(base, release, output):
    output.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(base_url=base, viewport={"width": 1440, "height": 1000})
        context.set_default_timeout(20000)
        context.set_default_navigation_timeout(60000)
        context.tracing.start(screenshots=True, snapshots=True, sources=True)
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        try:
            response = page.goto("/", wait_until="networkidle")
            assert response.status == 200, "Homepage HTTP status"
            expect(page.get_by_role("heading", name="工程知识库", exact=True)).to_be_visible()
            topics_data = json.loads(Path("docs/data/topics.json").read_text())
            expected_count = topics_data["count"]
            domains = yaml.safe_load(Path("docs/topics/_meta/navigation.yaml").read_text())["domains"]
            domain_names = [domain["title"] for domain in domains]
            assert len(domain_names) == 5, "Expected five engineering domains"
            expect(page.locator(".library-count")).to_contain_text(str(expected_count) + " 篇正文")
            expect(page.locator(".library-track h2")).to_have_text(domain_names)
            manifest = context.request.get("/release-manifest.json")
            assert manifest.ok and manifest.json()["release"] == release, "Stale production release"
            page.screenshot(path=str(output / "home.png"), full_page=True)

            page.get_by_role("button", name="搜索文章、专题或关键词", exact=True).click()
            query = page.locator('[data-md-component="search-query"]')
            results = page.locator('[data-md-component="search-result"]')
            query.fill("Outbox")
            outbox = results.locator('a[href*="S-DIST-06-outbox-inbox-fault-lab/"]').first
            expect(outbox).to_be_visible(timeout=20000)
            page.screenshot(path=str(output / "search-english.png"))
            outbox.click()
            page.wait_for_url("**" + OUTBOX + "**")
            expect(page.locator(".library-article h1")).to_contain_text("Outbox")
            page.get_by_role("button", name="搜索知识库", exact=True).click()
            query.fill("双分录")
            ledger = results.locator('a[href*="S-PAY-07-postgresql-double-entry-ledger-lab/"]').first
            expect(ledger).to_be_visible(timeout=20000)
            page.screenshot(path=str(output / "search-chinese.png"))
            ledger.click()
            page.wait_for_url("**" + ARTICLE + "**")
            expect(page.locator(".library-article h1")).to_contain_text("PostgreSQL 双分录账本")
            expect(page.locator(".library-article")).to_contain_text("并发扣款")
            canonical = page.locator('link[rel="canonical"]').get_attribute("href")
            assert canonical == base.rstrip("/") + ARTICLE, "Article canonical domain"
            page.locator('.md-sidebar--secondary a[href="#_2"]').click()
            expect(page).to_have_url(re.compile(r"#_2$"))
            expect(page.get_by_role("button", name="复制", exact=True).first).to_be_visible()
            page.screenshot(path=str(output / "article.png"))
            page.get_by_role("button", name="搜索知识库", exact=True).click()
            query.fill("zzzxqvnomatch987")
            expect(results).to_contain_text("没有找到符合条件的结果")
            query.press("Escape")
            expect(page.get_by_role("button", name="搜索知识库", exact=True)).to_be_focused()
            new_articles = {
                "S-PAY-08-temporal-money-workflows": "Temporal 资金长流程",
                "S-PAY-09-wallet-auth-siwe": "钱包登录与账号绑定",
                "S-PAY-10-go-typescript-web3-integration": "Go 与 TypeScript Web3 联调",
                "S-PAY-11-stablecoin-channel-operations": "稳定币渠道与资金运营",
            }
            for slug, title in new_articles.items():
                response = page.goto("/topics/18-web3-payments-stablecoin/" + slug + "/", wait_until="domcontentloaded")
                assert response.status == 200, slug
                expect(page.locator(".library-article h1")).to_contain_text(title)
            page.get_by_role("button", name="搜索知识库", exact=True).click()
            query.fill("Temporal")
            expect(results.locator('a[href*="S-PAY-08-temporal-money-workflows/"]').first).to_be_visible()
            query.press("Escape")
            onchain_articles = {
                "19-node-rpc-staking/S-NODE-11-transaction-execution-gateway-lab": "交易执行网关实战",
                "19-node-rpc-staking/S-NODE-12-indexer-query-data-quality-lab": "Indexer 查询服务实战",
                "14-dex-cex-engineering/S-EXCH-32-defi-protocol-integration-lab": "DeFi 协议接入实战",
            }
            for slug, title in onchain_articles.items():
                article_path = "/topics/" + slug + "/"
                response = page.goto(article_path, wait_until="domcontentloaded")
                assert response.status == 200, slug
                expect(page.locator(".library-article h1")).to_contain_text(title)
                assert page.locator('link[rel="canonical"]').get_attribute("href") == base.rstrip("/") + article_path
            page.screenshot(path=str(output / "defi-article.png"))
            for term, slug in [("交易执行网关", "S-NODE-11-transaction-execution-gateway-lab"),
                               ("Indexer 查询", "S-NODE-12-indexer-query-data-quality-lab"),
                               ("DeFi 协议接入", "S-EXCH-32-defi-protocol-integration-lab")]:
                page.get_by_role("button", name="搜索知识库", exact=True).click()
                query.fill(term)
                expect(results.locator('a[href*="' + slug + '/"]').first).to_be_visible()
                page.screenshot(path=str(output / (slug + "-search.png")))
                query.press("Escape")
            response = page.goto("/topics/18-web3-payments-stablecoin/S-PAY-08-temporal-money-workflows/#payment-e2e", wait_until="domcontentloaded")
            assert response.status == 200
            assert page.locator("#payment-e2e").count() == 1
            expect(page.get_by_role("heading", name="端到端实战：支付到链上兑换")).to_be_visible()
            expect(page.locator(".library-article")).to_contain_text("swap-in")
            expect(page.locator(".library-article a[href*='stablecoin-ops/e2e']").first).to_be_visible()
            page.screenshot(path=str(output / "payment-e2e.png"))
            page.get_by_role("button", name="搜索知识库", exact=True).click()
            query.fill("端到端实战")
            expect(results.locator('a[href*="S-PAY-08-temporal-money-workflows/"]').first).to_be_visible()
            query.press("Escape")
            page.goto("/topics/18-web3-payments-stablecoin/S-PAY-08-temporal-money-workflows/#operator-recovery", wait_until="domcontentloaded")
            assert page.locator("#operator-recovery").count() == 1
            expect(page.get_by_role("heading", name="人工核对与安全恢复")).to_be_visible()
            expect(page.locator(".library-article a[href*='e2e/RECOVERY.md']").first).to_be_visible()
            expect(page.locator(".library-article")).to_contain_text("release-signer")
            page.screenshot(path=str(output / "operator-recovery.png"))

            page.goto("/", wait_until="domcontentloaded")
            page.locator('.library-tracks a[href*="topics/22-quant-trading-engineering/"]').click()
            expect(page).to_have_url(base.rstrip("/") + "/topics/22-quant-trading-engineering/")
            expect(page.get_by_role("heading", name="22 量化交易工程")).to_be_visible()
            page.screenshot(path=str(output / "quant-module.png"))
            quant_topics = [topic for topic in json.loads(Path("docs/data/topics.json").read_text())["topics"]
                            if topic["id"].startswith("S-QUANT-")]
            assert {topic["id"] for topic in quant_topics} == {
                f"S-QUANT-{number:02d}" for number in range(1, 9)
            }, "Incomplete quantitative module metadata"
            for topic in quant_topics:
                article_path = "/" + topic["url"]
                response = page.goto(article_path, wait_until="domcontentloaded")
                assert response.status == 200, topic["id"]
                expect(page.locator(".library-article h1")).to_contain_text(topic["title"].split("：", 1)[0])
                expect(page.locator(".library-article")).to_contain_text("30 秒版")
                assert page.locator('link[rel="canonical"]').get_attribute("href") == base.rstrip("/") + article_path
                if topic["id"] == "S-QUANT-04":
                    page.screenshot(path=str(output / "quant-backtest.png"))
            for term, slug in [("量化开发", "S-QUANT-01-quant-development-architecture"),
                               ("回测", "S-QUANT-04-event-driven-backtesting"),
                               ("TWAP", "S-QUANT-05-oms-ems-execution-algorithms"),
                               ("Kill Switch", "S-QUANT-06-portfolio-risk-pnl-reconciliation")]:
                page.get_by_role("button", name="搜索知识库", exact=True).click()
                query.fill(term)
                expect(results.locator('a[href*="' + slug + '/"]').first).to_be_visible()
                page.screenshot(path=str(output / (slug + "-search.png")))
                query.press("Escape")

            response = page.goto("/topic-catalog/", wait_until="domcontentloaded")
            assert response.status == 200, "Catalog HTTP status"
            expect(page.locator(".library-shelf-title")).to_have_text(domain_names)
            for domain in domain_names:
                expect(page.get_by_role("heading", name=re.compile(r"^" + re.escape(domain) + r"（\d+ 篇）"))).to_be_visible()
            page.screenshot(path=str(output / "five-domain-catalog.png"), full_page=True)

            page.goto("/", wait_until="domcontentloaded")
            backend = page.locator(".library-track").filter(has_text="后端与系统工程")
            backend.get_by_role("link", name="Java 语言与生产工程", exact=True).click()
            expect(page).to_have_url(base.rstrip("/") + JAVA_MODULE)
            expect(page.locator(".md-content h1")).to_contain_text("23 Java 语言与生产工程")
            expect(page.locator(".md-content")).to_contain_text("16 篇")
            java_topics = [topic for topic in topics_data["topics"] if topic["id"].startswith("S-JAVA-")]
            assert {topic["id"] for topic in java_topics} == {f"S-JAVA-{n:02d}" for n in range(1, 17)}, "Incomplete Java module"
            for topic in java_topics:
                article_path = "/" + topic["url"]
                response = page.goto(article_path, wait_until="domcontentloaded")
                assert response.status == 200, topic["id"]
                expect(page.locator(".library-article h1")).to_contain_text(topic["title"].split("：", 1)[0])
                expect(page.locator(".library-article")).to_contain_text("30 秒版")
                expect(page.locator(".library-shelf.md-nav__item--active > .library-shelf-title")).to_have_text("后端与系统工程")
                assert page.locator('.library-nav a[aria-current="page"]').evaluate("link => link.href") == base.rstrip("/") + article_path
                assert page.locator('link[rel="canonical"]').get_attribute("href") == base.rstrip("/") + article_path
            page.screenshot(path=str(output / "java-article.png"))
            for term, slug in [("虚拟线程", "S-JAVA-07-virtual-threads-cancellation"),
                               ("Spring 事务", "S-JAVA-09-spring-transactions"),
                               ("JFR", "S-JAVA-04-jvm-diagnostics-jfr"),
                               ("资金预占", "S-JAVA-15-payment-reservation-lab")]:
                page.get_by_role("button", name="搜索知识库", exact=True).click()
                query.fill(term)
                result = results.locator('a[href*="' + slug + '/"]').first
                expect(result).to_be_visible()
                result.click()
                page.wait_for_url("**" + JAVA_MODULE + slug + "/**")

            page.goto("/topic-catalog/", wait_until="domcontentloaded")
            catalog_java = page.locator('.md-content table a[href$="topics/23-java-production-engineering/"]')
            expect(catalog_java).to_be_visible()
            catalog_java.click()
            expect(page).to_have_url(base.rstrip("/") + JAVA_MODULE)

            contract_shelf = page.locator(".library-shelf").filter(has_text="智能合约与协议开发")
            if not contract_shelf.locator(":scope > input").is_checked():
                contract_shelf.locator(":scope > .library-shelf-title").click()
            module_toggle = contract_shelf.locator('input[id^="library_2_"]').first
            if not module_toggle.is_checked():
                contract_shelf.locator('label.md-nav__link[for="' + module_toggle.get_attribute("id") + '"]').click()
            contract_shelf.locator('a[href$="13-solidity-contracts/"]').click()
            expect(page).to_have_url(base.rstrip("/") + CONTRACT_MODULE)
            expect(page.get_by_role("heading", name="13 Solidity 与合约工程")).to_be_visible()
            expect(page.locator(".md-content")).to_contain_text("14 篇")
            page.screenshot(path=str(output / "contract-module.png"), full_page=True)

            contract_topics = [topic for topic in topics_data["topics"] if topic["id"] in {
                f"S-SOLID-{number:02d}" for number in range(9, 15)
            }]
            assert len(contract_topics) == 6, "Missing new contract articles"
            for topic in contract_topics:
                article_path = "/" + topic["url"]
                response = page.goto(article_path, wait_until="domcontentloaded")
                assert response.status == 200, topic["id"]
                expect(page.locator(".library-article h1")).to_contain_text(topic["title"].split("：", 1)[0])
                expect(page.locator(".library-article")).to_contain_text("30 秒版")
                expect(page.locator(".library-shelf.md-nav__item--active > .library-shelf-title")).to_have_text("智能合约与协议开发")
                assert page.locator('.library-nav a[aria-current="page"]').evaluate("link => link.href") == base.rstrip("/") + article_path
                assert page.locator('link[rel="canonical"]').get_attribute("href") == base.rstrip("/") + article_path
            page.screenshot(path=str(output / "contract-article.png"), full_page=True)
            for term, slug in [("资金托管", "S-SOLID-14-escrow-settlement-lab"),
                               ("EIP-712", "S-SOLID-10-signature-authorization"),
                               ("ERC-4626", "S-SOLID-12-protocol-accounting-invariants")]:
                page.get_by_role("button", name="搜索知识库", exact=True).click()
                query.fill(term)
                result = results.locator('a[href*="' + slug + '/"]').first
                expect(result).to_be_visible()
                page.screenshot(path=str(output / (slug + "-search.png")))
                result.click()
                page.wait_for_url("**" + CONTRACT_MODULE + slug + "/**")
                expect(page.locator(".library-article h1")).to_be_visible()

            page.set_viewport_size({"width": 390, "height": 844})
            page.goto("/", wait_until="domcontentloaded")
            expect(page.locator(".library-track h2")).to_have_text(domain_names)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile horizontal overflow"
            page.screenshot(path=str(output / "mobile-home.png"), full_page=True)
            page.locator(".library-menu").click()
            for title in domain_names:
                expect(page.locator(".library-shelf-title").filter(has_text=title)).to_be_visible()
            contract_shelf = page.locator(".library-shelf").filter(has_text="智能合约与协议开发")
            if not contract_shelf.locator(":scope > input").is_checked():
                contract_shelf.locator(":scope > .library-shelf-title").click()
            module_toggle = contract_shelf.locator('input[id^="library_2_"]').first
            if not module_toggle.is_checked():
                contract_shelf.locator('label.md-nav__link[for="' + module_toggle.get_attribute("id") + '"]').click()
            page.screenshot(path=str(output / "mobile-sidebar.png"))
            contract_shelf.locator('a[href*="S-SOLID-14-escrow-settlement-lab/"]').click()
            expect(page.locator(".library-article h1")).to_contain_text("智能合约实战")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile article overflow"
            page.screenshot(path=str(output / "mobile-contract.png"))

            page.goto("/", wait_until="domcontentloaded")
            page.locator(".library-menu").click()
            backend_shelf = page.locator(".library-shelf").filter(has_text="后端与系统工程")
            if not backend_shelf.locator(":scope > input").is_checked():
                backend_shelf.locator(":scope > .library-shelf-title").click()
            java_module = backend_shelf.locator("li.md-nav__item--nested").filter(
                has=page.locator('a[href$="' + JAVA_MODULE.lstrip("/") + '"]')).first
            toggle = java_module.locator(":scope > input")
            if not toggle.is_checked():
                java_module.locator('label.md-nav__link[for="' + toggle.get_attribute("id") + '"]').click()
            java_module.locator('a[href*="S-JAVA-15-payment-reservation-lab/"]').click()
            expect(page.locator(".library-article h1")).to_contain_text("Java 支付实战")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile Java article overflow"
            page.screenshot(path=str(output / "mobile-java.png"))
            assert not errors, "Browser script errors: " + str(errors)
            (output / "result.json").write_text(json.dumps({
                "result": "passed", "release": release,
                "checks": ["home", "release", "article", "canonical", "toc", "code",
                           "english_search", "chinese_search", "empty_search", "focus", "page_errors",
                           "stablecoin_articles", "temporal_search", "onchain_articles",
                           "execution_search", "indexer_search", "defi_search", "payment_e2e_section", "payment_e2e_search", "operator_recovery_section",
                           "quant_home_entry", "quant_module", "quant_articles", "quant_canonicals",
                           "quant_chinese_search", "quant_backtest_search", "quant_execution_search", "quant_risk_search",
                           "five_domain_home", "five_domain_sidebar", "five_domain_catalog", "contract_module",
                           "six_contract_articles", "contract_canonicals", "contract_sidebar_active", "contract_search",
                           "mobile_home", "mobile_sidebar", "mobile_contract", "java_home_entry", "java_module",
                           "sixteen_java_articles", "java_canonicals", "java_sidebar_active", "java_search", "mobile_java"],
            }, indent=2) + "\n")
            print("Production browser checks passed: " + release)
        except Exception:
            page.screenshot(path=str(output / "failure.png"), full_page=True)
            raise
        finally:
            (output / "page-errors.json").write_text(json.dumps(errors, indent=2) + "\n")
            context.tracing.stop(path=str(output / "trace.zip"))
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="https://knowledgebase.wenyiapp.cn")
    parser.add_argument("--release", required=True)
    parser.add_argument("--output", type=Path, default=Path("smoke-results"))
    args = parser.parse_args()
    check(args.base_url, args.release, args.output)
