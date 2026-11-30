# Property-Mate — Dataset Documentation

## Purpose
This document defines the structure, annotation standards, and data-governance rules for building a permissioned evaluation and fine-tuning corpus across the five initial languages (**English, Kannada, Hindi, Tamil, Telugu**).

## Document Categories
- Sale Deeds
- Mother Deeds / Parent Deeds
- Encumbrance Certificates (Form 15 / Form 16)
- Khata (A-Khata, B-Khata, E-Khata, Extract, Transfer)
- RTC / Pahani & Mutation Records
- Survey Sketches (11E, Tippani, Atlas, Phodi)
- Gift, Partition, Release, Tenancy & Supporting Records

## Required Annotation Labels (`Property-NER`)
`SELLER`, `BUYER`, `PREVIOUS_OWNER`, `WITNESS`, `SURVEY_NUMBER`, `SUBDIVISION_NUMBER`, `PROPERTY_EXTENT`, `BOUNDARY`, `DOCUMENT_DATE`, `REGISTRATION_DATE`, `REGISTRATION_NUMBER`, `KHATA_NUMBER`, `VILLAGE`, `TALUK`, `DISTRICT`, `CONSIDERATION_AMOUNT`, `SUB_REGISTRAR_OFFICE`.

## Governance & Anti-Leakage Rules
1. Customer uploads are **never** added to training datasets without explicit, informed written consent.
2. All training/evaluation samples must be anonymised prior to storage outside temporary runtime sessions.
3. Train, validation, and test splits must be partitioned at the **property/document family level** so pages from the same deed never leak across splits.
4. No model accuracy metric may be published without a reproducible evaluation script run on the held-out test split.
