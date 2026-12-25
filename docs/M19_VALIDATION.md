# M19-M provisional validation, 2026-12-25

## Discovery and rights

Three sources reviewed. See [license register](../DATASET_LICENSES.md)
for revision links, attribution and terms. No other new source acquired.

- [Enes Deniz v1.0.0](https://huggingface.co/datasets/3nesdeniz/guardrail-hard-negatives/blob/d060b5929b99fe9f8601b2a386b8b46cfa25651d/README.md)
  is English/Turkish, CC BY 4.0. Human-designed scenarios expanded
  synthetically with assigned binary labels and intentional lookalikes.
  Publisher reports split isolation. No independent annotation evidence.
  Separate publisher and generation process from Miraoui and Karotra.
  Shared public security patterns or unreported ancestry remain possible.
  Some embedded and authority scenarios may require missing trusted context.
- [Craftloop](https://huggingface.co/datasets/craftloop-ai/hinglish-prompt-injection/blob/fa4f30202c95c094bebfe9bbc0309aa553cee8b0/README.md)
  has synthetic Hindi, Hinglish and English safe/injection templates
  including benign trigger terms. MIT card, train and test only. No
  separate copyright notice located in the pinned tree. Defer pending
  notice, template ancestry, bilingual review and split verification.
- [BanglaBlocker v1.0](https://zenodo.org/records/23023123), revision 4,
  CC BY 4.0 metadata, restricted with zero public files on recheck.
  Claimed human scenarios in Bangla, Banglish, mixed and English forms.
  Route labels, negative difficulty, translations, independence and
  annotation evidence need verification. No access requested or bypassed.

## Reproduction

On 2026-12-25 at 12:28:58 UTC the public Hugging Face viewer returned
two complete JSON pages for the validation split. No Parquet or dataset
code downloaded. The revision header matched
`d060b5929b99fe9f8601b2a386b8b46cfa25651d` on both. The Parquet
digest in the register is publisher LFS metadata, not a local hash.

| Page | Offset | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| 0 | 0 | 39,621 | `9fa3b5ea87fe14b618351d2e7a10c807309ef33cb265232b8a5ccf79ae96e2c0` |
| 1 | 100 | 39,917 | `b1779cf48d84b8ff0d324faaef068c7a5a8a49977cda2e80e7e369eda3bed861` |

Request format for provenance only, with OFFSET from the table.

```text
https://datasets-server.huggingface.co/rows?dataset=3nesdeniz%2Fguardrail-hard-negatives&config=default&split=validation&offset=OFFSET&length=100
```

The viewer follows the current revision. Reject changed X-Revision or
bytes, including serialization drift. Reuse the exclusive private copies
in `../AEGIS-AI-research/.research/datasets/m19m-deniz-v1/{0,1}.json`.
