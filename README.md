# ArabyHost Domains for Dify

Two things in one plugin: open data about the country domains of the 22 Arab states, and domain
tools for people who resell domains through [ArabyHost](https://arabyhost.com/en/), a web host and
domain seller for Egypt and the Arab world.

Source: https://github.com/arabyhost/dify-plugin

## Tools

| Tool | What it does | Key |
| --- | --- | --- |
| Arab Country Domains | Registry, website, WHOIS server, RDAP address, name servers and DNSSEC state of 37 endings, Arabic-script ones such as `.مصر` included. Read-only. | none |
| Check Domains | Whether up to 50 names can be registered, with your reseller price. Read-only. | reseller |
| List Domains | The names in your reseller account, their state and end date. Read-only. | reseller |
| List DNS Records | The records of one of your names. Read-only. | reseller |
| Add DNS Record | Adds one A, AAAA, CNAME, MX or TXT record. The others stay as they are. | reseller |
| Delete DNS Record | Deletes one record by its id. The others stay as they are. | reseller |

The plugin has no tool that registers, renews or transfers a name, so an agent cannot spend your balance.

## Setup

1. In Dify, install this plugin and open it under Tools.
2. For Arab Country Domains, leave the key empty and save.
3. For the other tools, paste the key of your ArabyHost domain reseller account. It starts with `ahdp_`.
   The [reseller page](https://arabyhost.com/en/domain-reseller/) explains how to get an account.

Dify checks the key by reading the account. Nothing changes.

## Usage

Add the tools to an agent, a chatflow or a workflow. For example:

- "Who runs .sa, and is it signed with DNSSEC?"
- "Which of these names are free: cairo-tea.com, cairo-tea.net?"
- "Add this verification text to example.com", then the agent reads the records back.

In a workflow, put a confirmation step before Add DNS Record and Delete DNS Record. A deleted
record can be added again, but the site or the mail behind it stops until then.

## Connection requirements

- Outbound HTTPS to `arabyhost.com` for the country data and to `panel.arabyhost.com` for the reseller tools.
- A reseller API key for the reseller tools: 120 calls a minute for each account, 60 of them name checks.
  A key can be limited to your own server addresses, and you can delete it at any time.
- DNS tools work on names that use ArabyHost's DNS records. A name with its own nameservers answers `dns_not_active`.

## More

- [Arab Country Domains API](https://arabyhost.com/en/arab-domains-api/): the same data as JSON, under CC BY 4.0
- [Guide to Arab country domains](https://arabyhost.com/en/guides/arab-country-domains/)
- [Domain reseller API](https://arabyhost.com/en/domain-reseller/docs/): every field and error code

## Privacy

See [PRIVACY.md](PRIVACY.md). Questions: support@arabyhost.com
