# Source acquisition inventory

This inventory transcribes candidate sources from pages 26-28 of the supplied plan. It does not inherit their claimed licences, currentness or dataset quality. English and Hinglish remain first; Kannada-only material is deferred. Each entry in [candidates.json](candidates.json) retains its intended use, unresolved fields and source URL. No listed corpus is loaded by the app.

## Acquisition order

Update, 9 October 2026: the parent FAQ remains held for third-party rights. The first health source is now the [scoped STOP Diarrhoea guidance](HEALTH_ACQUISITION.md), acquired through its official DHS Kerala copy. The original ordering below records the initial choice.

Start with the NHM JSY guideline and an English parent-facing immunisation document. The official indices were opened on 4 October 2026; the next phase must resolve exact files and permission applicability. The JSY landing page is also needed for comparison with older guideline conditions. The JSSK catalogue timed out; no contents were inferred.

## Candidates

| ID | Candidate | Intended use | Specific unresolved issue |
| --- | --- | --- | --- |
| nhm-jsy | [NHM Janani Suraksha Yojana](https://nhm.gov.in/nhm/index1.php?lang=1&level=3&lid=309&sublinkid=841) | Source-mapped scheme summary and, after review, deterministic screening | Guideline age and later amendments; mother and ASHA amounts must remain separate |
| nhm-jssk | [NHM Janani Shishu Suraksha Karyakram](https://www.nhm.gov.in/collections/index1.php?lang=1&level=3&lid=308&sublinkid=842) | Maternal and child scheme navigation and entitlements | Catalogue fetch timed out on 4 October; exact current files and applicable dates unresolved |
| dfs-pmjjby | [PM Jeevan Jyoti Bima Yojana](https://financialservices.gov.in/pmjjby) | Benefits, document requirements and steps after source review | Current insurance terms and upstream document rights |
| dfs-pmsby | [PM Suraksha Bima Yojana](https://financialservices.gov.in/pmsby) | Benefits, document requirements and steps after source review | Current insurance terms and upstream document rights |
| pfrda-apy | [Atal Pension Yojana FAQs](https://pfrda.org.in/w/faqs/atal-pension-yojana) | Source-mapped FAQ and navigation | Complete conditions and exclusions; do not infer rules from snippets |
| wcd-pmmvy | [PM Matru Vandana Yojana](https://wcd.gov.in/women/pradhan-mantri-matru-vandana-yojna) | Maternal scheme draft | Specific reuse permission and current version |
| ka-arogya | [Ayushman Bharat Arogya Karnataka](https://bengaluruurban.nic.in/en/healthdept/ayushman-bharth-arogya-karnataka/) | Karnataka source discovery | Legacy summary is not proof of current complete eligibility |
| nhm-diarrhoea | [NHM STOP Diarrhoea resources](https://www.nhm.gov.in/index4.php?lang=1&level=0&lid=839&linkid=540) | Candidate patient information; English/Hindi before Kannada | Exact leaflet/poster bytes, medical currency, logos/third-party rights and dosing exclusions |
| nhm-immunisation | [NHM immunisation guidelines and parent FAQ](https://www.nhm.gov.in/index1.php?lang=1&level=3&lid=378&sublinkid=944) | English parent-facing information draft | Select parent FAQ rather than professional treatment manual; verify edition and updated schedules |
| ncdc-diabetes | [NCDC Diabetes Mellitus Hindi FAQ](https://ncdc.mohfw.gov.in/uploads/pdf/Diabetes%20Mellitus%20Hindi%20FAQ.pdf) | Hindi evidence for later reviewed plain-language cards | Exact source date and NCDC-specific reuse policy |
| who-malaria | [WHO malaria fact sheet](https://www.who.int/news-room/fact-sheets/detail/malaria) | English background evidence | Current page version and applicable WHO reuse/translation terms |
| who-tb | [WHO tuberculosis fact sheet](https://www.who.int/news-room/fact-sheets/detail/tuberculosis) | English background evidence | Current page version and applicable WHO reuse/translation terms |
| fleurs | [Google FLEURS](https://huggingface.co/datasets/google/fleurs) | Small English/Hindi ASR comparison; later Kannada | Recheck card licence, exact revision, speaker/split overlap and read-speech limitations |
| indicvoices | [AI4Bharat IndicVoices](https://huggingface.co/datasets/ai4bharat/IndicVoices) | Diverse speech evaluation candidate | Gated access, conditions, consent provenance, subset and speaker splits |
| kathbath | [AI4Bharat Kathbath](https://huggingface.co/datasets/ai4bharat/Kathbath) | Read-speech baseline candidate | Gated access, exact licence and overlap with other benchmarks |
| hinge | [HinGE](https://huggingface.co/datasets/LingoIITGN/HinGE) | Hinglish normalization examples, never medical truth | Recheck licence/revision, annotations and related-example grouping |
| cstt-medical | [CSTT English-Hindi medical lexicon](https://www.shabd.education.gov.in/lexicon.jsp?lexicon=cstt_compr_Medical_EngHin_glossary) | Formal term candidates for a reviewed alias layer | Export/reuse rights and audience-friendly wording unresolved |
| shrutilipi | [AI4Bharat Shrutilipi](https://huggingface.co/datasets/ai4bharat/Shrutilipi) | Additional speech comparison candidate | Upstream media rights, alignment, revision and speaker overlap |
| vistaar | [AI4Bharat Vistaar](https://github.com/AI4Bharat/vistaar) | Evaluation harness and benchmark discovery | Repository licence does not establish every underlying dataset right |
| cstt-manual | [CSTT Shabd manual](https://www.shabd.education.gov.in/manual.pdf) | Understand lexicon access and scope | Administrative terminology is not a bulk Kannada medical export |
| mha-erss | [MHA Emergency Response Support System](https://www.mha.gov.in/en/commoncontent/emergency-response-support-system-erss) | Official manual emergency contact link | Already verified for contact navigation; no clinical detection rules inferred |
| nhsrc-emergency | [NHSRC emergency training index](https://nhsrcindia.org/hi/node/6311) | Acquire candidate emergency evidence for qualified review | Inspect each manual, professional audience, currency, rights and uncertainty behavior |
| mediq | [MEDIQ](https://github.com/ProxyAyush/MEDIQ) | Administrative question-style research only | Not a clinical answer gold set; check upstream rights |
| bharatschemes | [BharatSchemes](https://huggingface.co/datasets/satyajitdas/bharatschemes-v1) | Possible question formulations after review | Community answers are not policy truth; upstream rights and currency unresolved |
| indicvault | [IndicVault](https://huggingface.co/datasets/maya-research/IndicVault/blob/main/README.md) | Research broad synthetic data limitations | No established reviewed clinical subset; no corpus admission planned |
| indiemh | [IndieMH](https://huggingface.co/datasets/as3eem/IndieMH) | Assess whether any evaluation use fits the project | Gated access, non-commercial terms and sensitive mental-health scope require explicit review |
| indic-health-paper | [NLP4Health Indic health dialogue paper](https://aclanthology.org/2025.nlpai4health-main.5.pdf) | Research context and possible author-request candidate | Paper is not proof of downloadable licensed corpus; original paper not yet authenticated |
| comi-lingua | [COMI-LINGUA](https://github.com/lingo-iitgn/COMI-LINGUA) | Code-mix robustness candidate | Resolve reported README/licence inconsistency against actual files |
| coli-dravidian | [CoLI Dravidian 2024 dataset index](https://sites.google.com/view/coli-dravidian-2024/datasets) | Future Kannada code-mix comparison | Index/access candidate; exact files and licences unresolved |
| dravidian-codemix | [Dravidian-CodeMix](https://zenodo.org/records/4750858) | Future Kannada-English robustness | Verify licence and version; social sentiment labels are not health intents |

## Common unresolved fields

Every candidate still needs an exact artifact/version, bytes and checksum where appropriate, applicable permission evidence, currentness assessment and independent scope/language review before admission. An index page, paper or repository licence cannot settle rights for all linked files. No licence claim in the original plan was copied into an approval field.

PM-JAY needs an exact current official source. The two unnamed Karnataka welfare candidates stay unnamed. Several health topics have no selected exact document. Domain intent examples and consented rural speech samples must be created or acquired separately; community/synthetic data does not supply approved medical truth.

## Separation from shipped content

Acquisition metadata belongs in docs/sources; original bytes and extracts remain in the ignored data/raw store. Only individually admitted records may later enter data/knowledge. The Docker build context excludes this acquisition store. User narratives, account evidence and personal recordings do not belong in either source-control location.
