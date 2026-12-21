# Prompt spec: <name>

One of these per prompt file, kept beside it in the repository.

**Version** <v1 / v2 / v3, and what changed from the last one>

**Intent** What this prompt is for, in one sentence. If you need two, it is doing two jobs.

**Inputs** Every field passed in, and where each comes from.

**Output** The schema, or a pointer to the schema file. Name the fields that are enum
constrained and list the permitted values.

**Constraints** What the model must not do. Refusal conditions. What happens when a
required input is missing.

**Known failure modes** Cases where this prompt is wrong or unreliable, found during
evaluation. This section is the point of the document, so do not leave it empty.

**Score** Latest scorecard figures, per field, and the date of the run.
