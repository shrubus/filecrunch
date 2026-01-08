<details>
<summary><strong>📁 Source Code Layout</strong></summary>

```plaintext
src/billcruncher/
│
├── main.py
│
├── parse/
│   ├── base.py                  # BaseBillParser (template method)
│   ├── factory.py               # BillParserFactory: selects the right parser
│   ├── registry.py              # Central registry of supplier parsers
│   └── layouts/                 # Supplier‑specific layout parsing strategies
│       ├── supplier_1.py
│       └── supplier_2.py
│
└── utils/
    └── pdf.py                   # PDF helpers: extract text, regex search, preview pages
```
</details>


<details>
<summary><strong>⚙️ How the parser factory works</strong></summary>
(content coming soon)
</details>


<details>
<summary><strong>➕ How to add a new supplier</strong></summary>
(content coming soon)
</details>


<details>
<summary><strong>🖥️ CLI usage</strong></summary>
(content coming soon)
</details>


<details>
<summary><strong>🛠️ Development workflow</strong></summary>
(content coming soon)
</details>
