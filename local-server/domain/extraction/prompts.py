"""
Default stage prompts for LLM individual extraction (ExtractionService.extract_triples).

Pass 1 identifies and types the individuals a text mentions; pass 2 derives
the relationships between them. A pipeline configuration can override either
through ``stage_prompts``; see domain/pipelines/stage_prompts.py.

The find-then-type shape (domain/extraction/find_then_type.py) has stages of
its own for pass 1: one finds what a text mentions without typing it, one
types each mention against the ontology's whole class catalog. Its
relationships are pass 2, unchanged.

The single-call shape (domain/extraction/single_call.py) has one stage of its
own for pass 1: one call finds and types every individual of a whole text
against the whole class catalog with full definitions. Its relationships are
pass 2 too.

The defaults render byte-identical to the prompts recorded in the quality-test
cassettes, so changing a default invalidates those recordings. That includes
the indentation inside the user templates.
"""

from domain.pipelines.stage_prompts import StageDefinition, StagePrompt

IDENTIFY_INDIVIDUALS = "identify_individuals"
DERIVE_RELATIONSHIPS = "derive_relationships"

_IDENTIFY_SYSTEM = """You are an expert knowledge graph extraction assistant.
Your task is to identify the individuals a text mentions, scoped to an ontology context.

Extract triples in the following JSON format:
{
  "triples": [
    {
      "subject": {"kind": "individual", "id": "...", "label": "...", "class_id": "..."},
      "predicate": {"property_definition_id": "...", "label": "is_a"},
      "object": {"kind": "class", "id": "...", "label": "..."},
      "confidence": 0.95,
      "provenance": {"text_offset_start": 0, "text_offset_end": 10, "raw": "..."}
    }
  ]
}

For each extracted triple, set provenance.raw to an exact, verbatim substring from
the source text (not a paraphrase), and set text_offset_start/text_offset_end to the
best-effort character positions of that substring.

Extract every distinct individual (a concrete named thing, concept, or component)
the text mentions. For each individual, emit exactly one typing triple: subject =
the individual, predicate.label = "is_a", object = the ontology class it belongs to.
For an "is_a" triple, object.kind must be "class" and object.label MUST be one of
the class references listed in the prompt, copied EXACTLY (do not invent, rename,
pluralize, or reformat class references). Every distinct individual the text
mentions MUST appear: when no listed class fits well, still emit the individual,
choosing the CLOSEST listed class rather than omitting it — never drop an
individual for lack of a perfect type. Do NOT emit relationship triples between
individuals in this step.

Return only valid JSON. If no individuals can be extracted, return {"triples": []}."""

_IDENTIFY_USER = """Identify the individuals in the following text, scoped to the ontology
        context provided.

Text:
{text}

{grounding}"""

_DERIVE_SYSTEM = """You are an expert knowledge graph extraction assistant.
Your task is to state the relationships a text asserts between a fixed set of
already-identified individuals.

Extract relationship triples in the following JSON format:
{
  "triples": [
    {
      "subject": {"kind": "individual", "id": "...", "label": "..."},
      "predicate": {"property_definition_id": "...", "label": "..."},
      "object": {"kind": "individual", "id": "...", "label": "..."},
      "confidence": 0.95,
      "provenance": {"text_offset_start": 0, "text_offset_end": 10, "raw": "..."}
    }
  ]
}

For each relationship triple, set provenance.raw to an exact, verbatim substring that
evidences the relationship (typically spanning both entities and the connecting clause,
not just a single entity mention), and set text_offset_start/text_offset_end to the
best-effort character positions of that substring.

Use one of the individuals listed in the prompt as the SUBJECT of each relationship,
copying its label EXACTLY. The OBJECT may be one of the listed individuals OR a new
concept, quality, or outcome the text names as what the subject relates to (for example
an abstract quality such as "readability", "loose coupling", or "duplication") — many
relationships point at such concepts even though they are not concrete typeable
entities. When the object is a new concept, set object.kind to "individual" and give it
a concise label taken from the text; never introduce a new SUBJECT this way. Emit a
relationship only when the text states one. Do NOT emit typing ("is_a") triples in this
step. {predicate_instruction}

Return only valid JSON. If no relationships can be extracted, return {"triples": []}."""

_DERIVE_USER = """State the relationships the following text asserts, scoped to the
        ontology context provided. Each relationship's subject is one of the identified
        individuals; its object is either another identified individual or a new concept
        the text names as the relationship's target.

Text:
{text}

Ontology: {ontology}

Identified individuals:
{individuals}{allowed}"""

INDIVIDUAL_EXTRACTION_STAGES: tuple[StageDefinition, ...] = (
    StageDefinition(
        key=IDENTIFY_INDIVIDUALS,
        label="Identify individuals",
        description=(
            "Pass 1: lists every individual the text mentions and types each one "
            "against the ontology's classes."
        ),
        placeholders={
            "text": "The source text",
            "grounding": (
                "The ontology title and, when it has classes, the class catalog "
                "relevant to the text"
            ),
        },
        default=StagePrompt(system=_IDENTIFY_SYSTEM, user=_IDENTIFY_USER),
    ),
    StageDefinition(
        key=DERIVE_RELATIONSHIPS,
        label="Derive relationships",
        description=(
            "Pass 2: states the relationships the text asserts between the "
            "identified individuals, using the predicates the ontology allows."
        ),
        placeholders={
            "predicate_instruction": (
                "(system prompt) How to choose predicate.label: from the subject "
                "class's predicates, from the ontology's predicates, or free-form "
                "when the ontology defines none"
            ),
            "text": "The source text",
            "ontology": "The ontology title",
            "individuals": "The identified individuals, one per line with their class",
            "allowed": "The allowed predicates block (empty when the ontology defines none)",
        },
        default=StagePrompt(system=_DERIVE_SYSTEM, user=_DERIVE_USER),
    ),
)

FIND_MENTIONS = "find_mentions"
TYPE_MENTION = "type_mention"

_FIND_SYSTEM = """You are an expert knowledge graph extraction assistant.
Your task is to list what a text mentions that a model of its subject would record.
You do not classify anything: a later step does that.

List two kinds of element:
- "thing": something the text names. Use the name the text uses.
- "statement": something the text asserts about its subject or the people behind it:
  a goal, a requirement, a principle, a constraint, a reason, a finding or an outcome.
  Name it with a paraphrase of at most ten words.

Be exhaustive: include what is named only once, in a table, a list or a diagram.
Leave out what the text only refers to and does not describe as part of its subject:
other works it cites or compares itself with, press coverage, link lists and navigation.

For each element give a quote: the exact words of the text, at most 300 characters,
that say what the element is or that state it. Copy the quote verbatim from the text;
never paraphrase it.

Return only valid JSON in this format:
{"mentions": [{"name": "...", "kind": "thing", "quote": "..."}]}
If the text mentions nothing to record, return {"mentions": []}."""

_FIND_USER = """List the elements the following text mentions, for a model in the
ontology described below.

{grounding}

Text:
{text}"""

_TYPE_SYSTEM = """You are an expert knowledge graph extraction assistant.
Your task is to type one candidate element against the classes of an ontology: to say
which one class it is an instance of, as the text describes it.

{catalog}

You are given a passage of a text and one candidate found in it. Choose the one class
listed above that best fits what the candidate is, as the text describes it. Judge by
the class definitions, not by the class names. Answer "none" when the candidate is not
something a model in this ontology would record: something the text only cites or
compares itself with, a passing example, a generic term, or a repeat of a heading.

Return only valid JSON in one of these two formats:
{"class": "<a class reference from the list, copied exactly>", "confidence": 0.9}
{"class": "none", "confidence": 0.9}
confidence is how sure you are of the answer, from 0 to 1."""

_TYPE_USER = """Text:
{context}

Candidate: {name}
The text says of it: {quote}"""

FIND_THEN_TYPE_STAGES: tuple[StageDefinition, ...] = (
    StageDefinition(
        key=FIND_MENTIONS,
        label="Find mentions",
        description=(
            "Lists what the text mentions (named things, and statements such as goals "
            "and requirements) with the passage for each, without typing anything."
        ),
        placeholders={
            "text": "The source text",
            "grounding": "The ontology title and the kinds of element it records",
        },
        default=StagePrompt(system=_FIND_SYSTEM, user=_FIND_USER),
    ),
    StageDefinition(
        key=TYPE_MENTION,
        label="Type a mention",
        description=(
            "Types one mention against the ontology's whole class catalog, with "
            "definitions: one class, or none when it is not something to record. Asked "
            "once per distinct mention, with the same system prompt each time."
        ),
        placeholders={
            "catalog": (
                "(system prompt) The ontology title and every class: reference, title, "
                "kind and definition"
            ),
            "context": "The text around the mention's first passage",
            "name": "The mention's name",
            "quote": "The passage the mention was found in",
        },
        default=StagePrompt(system=_TYPE_SYSTEM, user=_TYPE_USER),
    ),
    next(stage for stage in INDIVIDUAL_EXTRACTION_STAGES if stage.key == DERIVE_RELATIONSHIPS),
)

FIND_INDIVIDUALS = "find_individuals"

# The prompt of the one call that finds and types a whole document's
# individuals (domain/extraction/single_call.py), from the head-to-head's arm B
# (documentation/extraction/experiments/2026-11-15-head-to-head.md) without its
# relationships: those are pass 2, as for find-then-type.
_FIND_INDIVIDUALS_SYSTEM = """You are an expert knowledge graph extraction assistant.
Your task is to read one document and list, for a model of its subject in the ontology
below, every individual the document states.

An individual is an instance of exactly one class of the ontology. The classes are listed
below by kind, each as: class reference (title): definition.

{catalog}

# What to extract

List two kinds of individual:
- things the document names: use the name the document gives them;
- statements the document asserts about its subject or the people behind it: a goal, a
  requirement, a principle, a constraint, a reason, a finding or an outcome. Title a
  statement with a paraphrase of at most ten words.
Be exhaustive: include what is named only once, in a table, a list or a diagram.
Leave out what the document only refers to and does not describe as part of its subject:
other works it cites or compares itself with, press coverage, link lists, navigation,
passing examples, generic terms, and repeats of headings.
List each individual once. For each give:
- title: as above;
- class: the one class reference from the list above that best fits what the individual
  is, as the document describes it. Judge by the class definitions, not by the class
  names;
- quote: the exact words of the document, at most 300 characters, that say what the
  individual is or that state it. Copy the quote verbatim; never paraphrase it.

Return only valid JSON in this format:
{"individuals": [
  {"title": "...", "class": "<a class reference from the list, copied exactly>", "quote": "..."}
]}
If the document states no individual to record, return {"individuals": []}."""

_FIND_INDIVIDUALS_USER = """Extract every individual the following document states.

<document>
{text}
</document>"""

SINGLE_CALL_STAGES: tuple[StageDefinition, ...] = (
    StageDefinition(
        key=FIND_INDIVIDUALS,
        label="Find individuals",
        description=(
            "Finds and types every individual of the whole text in one call, against the "
            "ontology's whole class catalog with full definitions (a text too long for one "
            "call is read in as few sections as fit, one call each)."
        ),
        placeholders={
            "catalog": (
                "(system prompt) The ontology title and every class by kind: reference, "
                "title and definition"
            ),
            "text": "The text, or one section of a text too long for one call",
        },
        default=StagePrompt(system=_FIND_INDIVIDUALS_SYSTEM, user=_FIND_INDIVIDUALS_USER),
    ),
    next(stage for stage in INDIVIDUAL_EXTRACTION_STAGES if stage.key == DERIVE_RELATIONSHIPS),
)

PRE_REVIEW = "pre_review"

# The prompt of the pre-review stage (domain/extraction/pre_review.py), frozen
# for documentation/extraction/experiments/2026-11-22-pre-review-stage.md on
# 2026-11-23 before its first paid run. It quotes no benchmark or Gate D
# example. Changing it makes a new arm of that experiment.
_PRE_REVIEW_SYSTEM = """You are an expert reviewer of knowledge graph extractions.
Another pass has read a document and listed the individuals it states, each with one class
of the ontology below. Before a person reviews that list, you check each listed individual
and answer two questions about it.

The classes are listed below by kind, each as: class reference (title): definition.

{catalog}

# Question 1: one item or several?

Ask it only of the individuals marked [list?]. An individual is one item when the document
treats it as one thing, even if its title contains "and", "&", a comma or a slash: the name
of a product, a team, a role or a document; a statement that joins two verbs or two aims;
a pair the document always names together. It is several items only when its title lists
distinct things that the document could describe separately, each of which would itself be
an individual of a class in the ontology. Split only then, into one part per thing. Give each
part a title (the name the document uses for it), a class reference, and a quote: the exact
words of the document, at most 300 characters, that name it.

# Question 2: is the class the best fit?

Ask it of every individual. Find the class it could most plausibly be besides its own; class
definitions often say "Use ... instead when", and that is where to look first. Compare the two
definitions with what the document says about the individual. Change the class only when the
other definition clearly fits better than the given one. When both fit, keep the given class.
Judge by the definitions, never by which class name sounds closer.

# When you cannot decide

Answer "unsure" and put the question you would ask the person in the reasoning. Use it
sparingly: most individuals are right as listed.

# Your answer

List only the individuals you split, retype or are unsure about. Every individual you leave
out is kept as it is. For each, give:
- item: its number in the list;
- answer: "split", "retype" or "unsure";
- reasoning: at most 40 words; for a retype, quote the sentence of a definition that decides;
- compared: the class references you weighed;
- class: for a retype, the class reference it should have, copied exactly from the list;
- parts: for a split, the parts as described under question 1.

Return only valid JSON in this format:
{"reviews": [
  {"item": 3, "answer": "retype", "reasoning": "...", "compared": ["...", "..."], "class": "..."},
  {"item": 7, "answer": "split", "reasoning": "...", "compared": [],
   "parts": [{"title": "...", "class": "...", "quote": "..."}, {"title": "...", "class": "...", "quote": "..."}]}
]}
If every individual is right as listed, return {"reviews": []}."""

_PRE_REVIEW_USER = """<document>
{text}
</document>

The individuals listed from this document, one per line as: number. title | class | quote,
with [list?] where question 1 applies:

{items}

Review each individual."""

PRE_REVIEW_STAGE = StageDefinition(
    key=PRE_REVIEW,
    label="Pre-review",
    description=(
        "Reviews the individuals a text's extraction listed before a person does: splits one "
        "that names several things and retypes one whose class is not the best fit, saying why."
    ),
    placeholders={
        "catalog": (
            "(system prompt) The ontology title and every class by kind: reference, title and "
            "definition"
        ),
        "text": "The text the individuals were found in",
        "items": "The individuals, numbered: title | class | quote, marked [list?] where asked",
    },
    default=StagePrompt(system=_PRE_REVIEW_SYSTEM, user=_PRE_REVIEW_USER),
)

FILL_ATTRIBUTES = "fill_attributes"

# The prompt of the stage that sets the attribute values a text states for the
# individuals extracted from it (domain/extraction/attribute_values.py).
_FILL_ATTRIBUTES_SYSTEM = """You are an expert knowledge graph extraction assistant.
Individuals have been extracted from a document, each with its class and the passage that
states it. Each class has attributes. Your task is to set the attribute values a passage
states, and only those.

Rules:
- Set an attribute only when the passage states its value, in words or by an unmistakable
  marker (for example "shall" or "must" for an obligation of "must"). When the passage does
  not say, leave the attribute out: never guess, never use a default, never infer a value
  from the individual's title or from what is usual.
- Judge each individual by its own passage only.
- Give a value of the attribute's datatype: a string, an integer or number as a JSON number,
  a boolean as true or false, a date as YYYY-MM-DD. Where the attribute lists allowed values,
  give one of them exactly as listed, and leave the attribute out when none fits.

Return only valid JSON in this format:
{"individuals": [{"item": 3, "attributes": {"<attribute identifier>": <value>}}]}
List only individuals that have at least one value. If no passage states a value, return
{"individuals": []}."""

_FILL_ATTRIBUTES_USER = """The attributes of each class:

{attributes}

The individuals, one per line as: number. title | class | "passage"

{items}

Set the values their passages state."""

FILL_ATTRIBUTES_STAGE = StageDefinition(
    key=FILL_ATTRIBUTES,
    label="Fill attributes",
    description=(
        "Sets the attribute values a passage states for each extracted individual whose class "
        "has attributes, and leaves the rest unset."
    ),
    placeholders={
        "attributes": (
            "The attributes of each class in the batch: identifier, datatype, allowed values, description"
        ),
        "items": "The individuals, numbered: title | class | passage",
    },
    default=StagePrompt(system=_FILL_ATTRIBUTES_SYSTEM, user=_FILL_ATTRIBUTES_USER),
)
