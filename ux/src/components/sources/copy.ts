/** User-facing text for the Sources page and the extract flow. */
export const sourcesCopy = {
  page: {
    eyebrow: (taxonomy: string, dataset?: string) =>
      dataset ? `DATA · ${taxonomy} · dataset ${dataset}` : `DATA · ${taxonomy} · sources`,
    title: "Sources",
    subtitle:
      "Manuals, web pages and notes to extract from. A source keeps its text with page and character offsets, so every extracted candidate points back to the passage it came from.",
    taxonomyLabel: "Taxonomy",
    datasetLabel: "Dataset",
    allDatasets: "All datasets",
    count: (n: number) => (n === 1 ? "1 source" : `${n} sources`),
    loadError: "Failed to load sources",
    footnote:
      "Extracting a source again makes a new proposal and supersedes its open one. Removing a source keeps the entities already applied from it; their provenance still names it.",
    noTaxonomy: "Create a taxonomy first: sources belong to a taxonomy and one of its datasets.",
  },
  add: {
    heading: "ADD A SOURCE",
    modeLabel: "Source type",
    modes: { file: "File", url: "Web page", text: "Text" },
    datasetLabel: "Add to dataset",
    defaultDatasetBefore: "This taxonomy has no dataset yet. The source goes into a new dataset, ",
    defaultDatasetName: "default",
    defaultDatasetAfter: ", made when you add it.",
    dropTitle: "Drop a file here, or choose one",
    dropHint:
      "PDF, Markdown, HTML or plain text, up to 50 MB. Scanned PDFs without a text layer are refused for now.",
    uploading: (name: string) => `Uploading ${name}…`,
    urlLabel: "Web page",
    urlHint:
      "Fetched once and kept. The page's main text is extracted; menus and footers are dropped.",
    urlRequired: "Enter the page's address.",
    urlInvalid: "Enter an http or https address.",
    fetchButton: "Fetch page",
    titleLabel: "Title",
    titlePlaceholder: "Water heater service notes",
    titleRequired: "Enter a title.",
    textLabel: "Text",
    textHint: "Kept as a source like any file, so its candidates point back to it.",
    textPlaceholder: "Paste text",
    textRequired: "Paste the text.",
    addButton: "Add source",
    added: (title: string) => `Added “${title}”`,
    fetching: "Fetching the page. Its row updates when it's read.",
    failed: "Could not add the source.",
  },
  table: {
    source: "Source",
    kind: "Kind",
    status: "Status",
    lastExtraction: "Last extraction",
    added: "Added",
    actions: "Actions",
    notExtracted: "Not extracted yet",
    extract: "Extract",
    extractAgain: "Extract again",
    extractLabel: (title: string) => `Extract ${title}`,
    removeLabel: (title: string) => `Remove ${title}`,
    openProposal: "Open proposal",
    runProgress: (done: number, total: number) => `chunk ${Math.min(done + 1, total)} of ${total}`,
    /** A run that says which stage it is in; `done` and `total` are the stage's own count. */
    stageProgress: {
      find_individuals: (done: number, total: number) =>
        total > 1
          ? `finding individuals, section ${Math.min(done + 1, total)} of ${total}`
          : "finding individuals",
      find_mentions: (done: number, total: number) =>
        `finding mentions, chunk ${Math.min(done + 1, total)} of ${total}`,
      type_mention: (done: number, total: number) => `typing mentions, ${done} of ${total}`,
      derive_relationships: (done: number, total: number) =>
        `reading relationships, chunk ${Math.min(done + 1, total)} of ${total}`,
      candidate_identification: (done: number, total: number) =>
        `listing candidates, chunk ${Math.min(done + 1, total)} of ${total}`,
      definition_synthesis: () => "writing definitions",
      placement: () => "placing candidates",
      connection_proposal: () => "proposing connections",
      disambiguation: () => "separating senses",
    },
    runStarting: "starting",
    followRun: "Extracting…",
    noCandidates: "No candidates found",
    nothingProposed: "Nothing proposed",
    noProposal: "No proposal",
    foundCount: (n: number) => (n === 1 ? "1 found" : `${n} found`),
    interrupted: "Stopped when the app closed",
    runEnded: (status: string) => `Run ${status.toLowerCase()}`,
    openSchemaProposal: "Open schema proposal",
    operations: (n: number) => (n === 1 ? "1 op" : `${n} ops`),
  },
  empty: {
    title: "No sources yet",
    description: "Add a manual, a web page or a note above to extract individuals from it.",
  },
  remove: {
    title: "Remove source",
    message: (title: string) =>
      `Remove “${title}”? Its file and text are deleted. Entities already applied from it keep their provenance.`,
    confirm: "Remove",
    removed: (title: string) => `Removed “${title}”`,
    failed: "Could not remove the source.",
  },
  extract: {
    eyebrow: (kind: string, taxonomy: string) => `SOURCE · ${kind} · ${taxonomy}`,
    subtitle: (detail: string, age: string, dataset: string) =>
      `${detail} · added ${age} to dataset ${dataset}`,
    loadError: "Failed to load the source",
    notReady:
      "This source isn't ready to extract: it is still being fetched, or it couldn't be read.",
    configureTitle: "Extract",
    configureSubtitle:
      "Candidates land as one proposal in the review queue. Nothing changes the dataset until it is applied there.",
    datasetLabel: "Dataset",
    datasetHint:
      "The proposal, and every individual it creates, belongs to this dataset. Near matches are looked for here.",
    individualRunLegend: "Individual extraction",
    schemaRunLegend: "Schema extraction",
    schemaLabel: "Also suggest schema changes",
    schemaHint:
      "Runs schema extraction too. New classes and predicates go in a separate proposal, since schema changes follow the taxonomy's approval policy.",
    schemaMirroredHint:
      "Not available here: this taxonomy mirrors a client's spec, so only that client proposes schema changes, over MCP.",
    skipBoilerplateLabel: "Skip boilerplate and other languages",
    skipBoilerplateHint:
      "Leaves out warranty, safety, legal and contact sections, and copies of the text in other languages. Each run lists what it skipped. English sources only: in a source in another language nothing is skipped, and the extraction says so.",
    pagesLabel: "Pages",
    pagesHint: "Optional. Leave out index or appendix pages to save time and cost.",
    pagesPlaceholder: "e.g. 1-12, 15",
    /** `chunks` is a count or a range ("3–6"); `cost` likewise, when a price is known. */
    estimate: (chunks: string, schema: boolean, dataset: string, cost?: string) => {
      const chunkText = chunks === "1" ? "about 1 chunk" : `about ${chunks} chunks`;
      const runs = schema
        ? `Two runs, two proposals: individuals for dataset ${dataset}, and schema suggestions.`
        : `One run, one proposal for dataset ${dataset}.`;
      return `Rough estimate: ${chunkText}${cost ? `, ${cost}` : ""}. ${runs}`;
    },
    cancel: "Cancel",
    start: "Start extraction",
    startFailed: "Could not start the extraction.",
    fromScratch: "Review from scratch",
    fromScratchHint: (dataset: string) =>
      `Or model it yourself: open an empty review for dataset ${dataset} and add every element from the text. It is timed like any review, and Review value shows it as the baseline the pipelines are measured against.`,
    fromScratchFailed: "Could not start the review.",
    runningTitle: "Extracting",
    runningSubtitle:
      "You can leave this page. The run carries on, and the source's row shows its progress.",
    starting: "Starting…",
    chunkHeadline: (done: number, total: number) =>
      `Chunk ${Math.min(done + 1, total)} of ${total}`,
    percentLabel: (percent: number) => `${percent}% of chunks read`,
    /**
     * A run that says which stage it is in (single-call, find-then-type): what
     * it is doing and how far through that it is. A chunk is read once its
     * relationships are.
     */
    stages: {
      find_individuals: {
        label: "Find individuals",
        headline: (done: number, total: number) =>
          total > 1
            ? `Finding individuals: section ${Math.min(done + 1, total)} of ${total}`
            : "Finding individuals in the whole text",
        percentLabel: (percent: number) => `${percent}% of the text read for individuals`,
      },
      find_mentions: {
        label: "Find mentions",
        headline: (done: number, total: number) =>
          `Finding mentions: chunk ${Math.min(done + 1, total)} of ${total}`,
        percentLabel: (percent: number) => `${percent}% of chunks searched for mentions`,
      },
      type_mention: {
        label: "Type mentions",
        headline: (done: number, total: number) => `Typing mentions: ${done} of ${total}`,
        percentLabel: (percent: number) => `${percent}% of mentions typed`,
      },
      derive_relationships: {
        label: "Read relationships",
        headline: (done: number, total: number) =>
          `Reading relationships: chunk ${Math.min(done + 1, total)} of ${total}`,
        percentLabel: (percent: number) => `${percent}% of chunks read`,
      },
      candidate_identification: {
        label: "List candidates",
        headline: (done: number, total: number) =>
          `Listing candidates: chunk ${Math.min(done + 1, total)} of ${total}`,
        percentLabel: (percent: number) => `${percent}% of chunks searched for candidates`,
      },
      definition_synthesis: {
        label: "Write definitions",
        headline: () => "Writing definitions for the candidates",
        percentLabel: (percent: number) => `${percent}% of the definitions written`,
      },
      placement: {
        label: "Place candidates",
        headline: () => "Placing the candidates in the taxonomy",
        percentLabel: (percent: number) => `${percent}% of the candidates placed`,
      },
      connection_proposal: {
        label: "Propose connections",
        headline: () => "Proposing connections between the candidates",
        percentLabel: (percent: number) => `${percent}% of the connections proposed`,
      },
      disambiguation: {
        label: "Separate senses",
        headline: () => "Separating the senses of ambiguous terms",
        percentLabel: (percent: number) => `${percent}% of the senses separated`,
      },
    },
    stagesLabel: "Stages of the run",
    stageState: { done: "done", current: "in progress", waiting: "waiting" },
    cancelRun: "Cancel run",
    cancelFailed: "Could not cancel the run.",
    schemaRun: "Schema suggestions",
    /** Before the chip naming the implementation and version that produced the proposal. */
    producedBy: "Produced by",
    doneTitle: "Proposal ready",
    /** Some chunks failed, so the proposal lacks what they hold, or part of it. */
    partialDoneTitle: "Partial proposal ready",
    doneSubtitle: (title: string, dataset?: string) =>
      dataset ? `Extraction: ${title} · dataset ${dataset}` : `Extraction: ${title}`,
    operations: "Operations",
    newIndividuals: "New individuals",
    relationships: "Relationships",
    nearMatches: "Near matches",
    schemaDoneTitle: "Schema proposal ready",
    noCandidatesTitle: "No candidates found",
    noCandidatesMessage: "The run read every chunk and found nothing to propose.",
    /** For a run some of whose chunks failed: it did not read every chunk. */
    nothingInReadChunksMessage: "The chunks that were read found nothing to propose.",
    nothingProposedTitle: "Nothing proposed",
    /** `found` is 0 when the run didn't count its candidates (an unchunked run). */
    nothingProposedMessage: (found: number) =>
      found > 0
        ? `The chunks found ${found === 1 ? "1 candidate" : `${found} candidates`}, but none could be proposed.`
        : "Candidates were found, but none could be proposed.",
    skippedLabel: "Not proposed",
    backToSources: "Back to sources",
    reviewProposal: "Review proposal",
    reviewSchemaProposal: "Review schema proposal",
    failedTitle: "Extraction failed",
    cancelledTitle: "Run cancelled",
    cancelledMessage: "The run stopped. Nothing was proposed.",
    interruptedTitle: "Stopped when the app closed",
    interruptedMessage:
      "The run was extracting when Context Studio closed, and it doesn't resume. Nothing was proposed; extract again to start over.",
    runLoadTitle: "Couldn't load this run",
    runMissing: "This run no longer exists. Extract again to start a new one.",
    tryAgain: "Extract again",
  },
  chunks: {
    heading: "CHUNKS · BY SECTION",
    count: (n: number, pages: number) =>
      `${n === 1 ? "1 chunk" : `${n} chunks`}${pages > 1 ? ` · ${pages} pages` : ""}`,
    estimated: (range: string) => (range === "1" ? "about 1 chunk" : `about ${range} chunks`),
    chunk: (n: number) => `Chunk ${n}`,
    waiting: "waiting",
    reading: "reading",
    read: "read",
    /**
     * A staged run (find-then-type, single-call): the chunk is being searched, or has been.
     * "Searched" says nothing of what was found: the run tells only at its end
     * which chunks gave candidates and which failed.
     */
    finding: "finding mentions",
    /** A single-call run: the whole text, every chunk with it, is being read for individuals. */
    findingIndividuals: "finding individuals",
    searchedForIndividuals: "searched for individuals",
    searched: "searched for mentions",
    readingRelationships: "reading relationships",
    found: (n: number) => `${n} found`,
    failed: "failed",
    /** A chunk that failed in part: what it still gave. */
    partlyRead: (n: number) => `${n} found, incomplete`,
    note: "Split at headings, about 8k characters each, never mid-sentence. Candidates found in several chunks merge into one operation with every passage as evidence.",
  },
} as const;
