import "@testing-library/jest-dom/vitest";
import React from "react";
import { afterEach, beforeEach, vi } from "vitest";
import { cleanup } from "@testing-library/react";

// Mock @tinkermonkey/heimdall-ui — the package bundles its own React JSX runtime
// which accesses ReactCurrentDispatcher before React initializes in jsdom.
vi.mock("@tinkermonkey/heimdall-ui", () => ({
  useFocusTrap: () => {},
  useBodyOverflow: () => {},
  Button: React.forwardRef(
    (
      { variant = "primary", size = "md", icon: _icon, className = "", children, ...props }: any,
      ref: any,
    ) =>
      React.createElement(
        "button",
        {
          ref,
          className: ["btn", `btn--${variant}`, `btn--${size}`, className]
            .filter(Boolean)
            .join(" "),
          type: "button",
          ...props,
        },
        children,
      ),
  ),
  TextInput: React.forwardRef(
    ({ mono = false, error = false, className = "", ...props }: any, ref: any) =>
      React.createElement("input", {
        ref,
        type: "text",
        className: [
          "text-input",
          mono && "text-input--mono",
          error && "text-input--error",
          className,
        ]
          .filter(Boolean)
          .join(" "),
        ...props,
      }),
  ),
  TextArea: React.forwardRef(
    ({ mono = false, error = false, className = "", ...props }: any, ref: any) =>
      React.createElement("textarea", {
        ref,
        className: ["text-area", mono && "text-area--mono", error && "text-area--error", className]
          .filter(Boolean)
          .join(" "),
        ...props,
      }),
  ),
  Select: (() => {
    const S: any = React.forwardRef(
      (
        {
          error = false,
          className = "",
          onChange,
          children,
          ariaLabel,
          placement: _p,
          multiple = false,
          values,
          onValuesChange,
          ...props
        }: any,
        ref: any,
      ) =>
        React.createElement(
          "select",
          {
            ref,
            className: ["select", error && "select--error", className].filter(Boolean).join(" "),
            "aria-label": ariaLabel,
            ...(multiple
              ? {
                  // Multi mode: a native multiple select reporting the whole selection.
                  multiple: true,
                  value: values,
                  onChange: onValuesChange
                    ? (e: any) =>
                        onValuesChange(
                          Array.from(e.target.selectedOptions, (o: any) => o.value as string),
                        )
                    : undefined,
                }
              : { onChange: onChange ? (e: any) => onChange(e.target.value) : undefined }),
            ...props,
          },
          children,
        ),
    );
    S.Item = ({ value, children, description: _d }: any) =>
      React.createElement("option", { value }, children);
    S.SectionTitle = ({ children }: any) =>
      React.createElement("option", { disabled: true, value: "" }, children);
    S.CheckboxItem = ({ value, children, description: _d }: any) =>
      React.createElement("option", { value }, children);
    return S;
  })(),
  RelationshipBuilder: ({
    "data-testid": testId,
    value: _value,
    onChange: _onChange,
    sourceQuery: _sq,
    onSourceQueryChange: _osqc,
    targetQuery: _tq,
    onTargetQueryChange: _otqc,
    sourceResults: _sr,
    targetResults: _tr,
    onSourceClear: _osc,
    onTargetClear: _otc,
    predicates: _predicates,
    ...props
  }: any) =>
    React.createElement("div", { "data-testid": testId ?? "relationship-builder", ...props }),
  // A combobox input plus its results as options; picking one calls onSelect.
  EntityPicker: ({
    query,
    onQueryChange,
    results = [],
    onSelect,
    onClear: _onClear,
    inputId,
    placeholder,
    placement: _placement,
    disabled,
    ...props
  }: any) =>
    React.createElement(
      "div",
      { className: "entity-picker", ...props },
      React.createElement("input", {
        id: inputId,
        role: "combobox",
        value: query,
        placeholder,
        disabled,
        onChange: (e: any) => onQueryChange(e.target.value),
      }),
      React.createElement(
        "div",
        { role: "listbox" },
        results.map((r: any) =>
          React.createElement(
            "div",
            { key: r.id, role: "option", "aria-selected": false, onClick: () => onSelect(r) },
            r.label,
          ),
        ),
      ),
    ),
  Toast: ({ isOpen, onClose, title, subtitle, variant = "info", duration = 4000, ...props }: any) => {
    React.useEffect(() => {
      if (isOpen && duration) {
        const timer = setTimeout(onClose, duration);
        return () => clearTimeout(timer);
      }
    }, [isOpen, duration, onClose]);

    if (!isOpen) return null;

    const urgent = variant === "error" || variant === "warning";
    return React.createElement(
      "div",
      {
        className: `toast toast--${variant}`,
        role: urgent ? "alert" : "status",
        "aria-live": urgent ? "assertive" : "polite",
        "aria-atomic": "true",
        ...props,
      },
      React.createElement("div", { className: "toast__title" }, title),
      subtitle && React.createElement("div", { className: "toast__subtitle" }, subtitle),
      React.createElement(
        "button",
        { className: "toast__close", onClick: onClose, "aria-label": "Dismiss notification" },
        "✕",
      ),
    );
  },
  Modal: React.forwardRef(
    (
      { isOpen, onClose, title, subtitle, children, footer, className = "", ...props }: any,
      ref: any,
    ) => {
      React.useEffect(() => {
        if (isOpen) {
          document.body.style.overflow = "hidden";
        }
        return () => {
          document.body.style.overflow = "";
        };
      }, [isOpen]);

      React.useEffect(() => {
        if (!isOpen) return;
        const handleEscape = (e: KeyboardEvent) => {
          if (e.key === "Escape") {
            onClose();
          }
        };
        document.addEventListener("keydown", handleEscape);
        return () => {
          document.removeEventListener("keydown", handleEscape);
        };
      }, [isOpen, onClose]);

      if (!isOpen) return null;
      const handleBackdropClick = (e: React.MouseEvent) => {
        if (e.target === e.currentTarget) {
          onClose();
        }
      };
      return React.createElement(
        "div",
        { className: "modal-backdrop", onClick: handleBackdropClick, ...props, ref },
        React.createElement(
          "div",
          {
            className: ["modal", className].filter(Boolean).join(" "),
            role: "dialog",
            "aria-modal": "true",
          },
          title &&
            React.createElement(
              "div",
              { className: "modal__header" },
              React.createElement(
                "div",
                { className: "modal__header-text" },
                React.createElement("div", { className: "modal__title" }, title),
                subtitle && React.createElement("div", { className: "modal__subtitle" }, subtitle),
              ),
              React.createElement(
                "button",
                {
                  className: "modal__close",
                  onClick: onClose,
                  "aria-label": "Close dialog",
                  type: "button",
                },
                React.createElement("span", {}, "✕"),
              ),
            ),
          React.createElement("div", { className: "modal__body" }, children),
          footer && React.createElement("div", { className: "modal__footer" }, footer),
        ),
      );
    },
  ),
  PipelineCard: React.forwardRef(
    (
      {
        pipeline,
        onRun,
        _onCancel,
        _onOptions,
        footerContent,
        compact,
        _selected,
        _headerAction,
        className = "",
        ...props
      }: any,
      ref: any,
    ) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["pipeline-card", compact && "pipeline-card--compact", className]
            .filter(Boolean)
            .join(" "),
          "data-testid": "pipeline-card",
          ...props,
        },
        React.createElement("div", { className: "pipeline-card__name-mono" }, pipeline?.name),
        pipeline?.id &&
          React.createElement("div", { className: "pipeline-card__id-mono" }, pipeline.id),
        pipeline?.description &&
          React.createElement(
            "p",
            { className: "pipeline-card__description" },
            pipeline.description,
          ),
        React.createElement(
          "span",
          { className: "pipeline-card__status", "data-status": pipeline?.status },
          pipeline?.status,
        ),
        (pipeline?.flow ?? []).map((node: any) =>
          React.createElement("div", { key: node.id, className: "pipeline-card__node" }, node.name),
        ),
        onRun &&
          pipeline?.status !== "running" &&
          React.createElement(
            "button",
            { type: "button", "data-testid": "pipeline-run-btn", onClick: onRun },
            "Run",
          ),
        React.createElement("div", { className: "pipeline-card__foot" }, footerContent),
      ),
  ),
  InspectorPanel: (() => {
    const IP: any = React.forwardRef(
      (
        { eyebrow, title, id, version, actions, children, className = "", ...props }: any,
        ref: any,
      ) =>
        React.createElement(
          "div",
          { ref, className: ["inspector-panel", className].filter(Boolean).join(" "), ...props },
          eyebrow && React.createElement("div", { className: "inspector-panel__eyebrow" }, eyebrow),
          React.createElement("div", { className: "inspector-panel__title" }, title),
          id && React.createElement("span", { className: "inspector-panel__id" }, id),
          version != null &&
            React.createElement("span", { className: "inspector-panel__version" }, version),
          actions && React.createElement("div", { className: "inspector-panel__actions" }, actions),
          React.createElement("div", { className: "inspector-panel__body" }, children),
        ),
    );
    IP.Section = ({ title, count, actions, children, className = "", ...props }: any) =>
      React.createElement(
        "div",
        { className: ["inspector-panel__section", className].filter(Boolean).join(" "), ...props },
        React.createElement(
          "div",
          { className: "inspector-panel__section-title" },
          title,
          count != null &&
            React.createElement(
              "span",
              { className: "inspector-panel__section-count" },
              `· ${count}`,
            ),
        ),
        actions &&
          React.createElement("div", { className: "inspector-panel__section-actions" }, actions),
        children &&
          React.createElement("div", { className: "inspector-panel__section-content" }, children),
      );
    IP.PropertySection = ({
      title,
      count,
      actionLabel,
      onAction,
      rows = [],
      className = "",
      ...props
    }: any) =>
      React.createElement(
        "div",
        {
          className: ["inspector-panel__property-section", className].filter(Boolean).join(" "),
          ...props,
        },
        React.createElement(
          "span",
          { className: "inspector-panel__property-section-title" },
          title,
        ),
        count != null &&
          React.createElement(
            "span",
            { className: "inspector-panel__property-section-count" },
            count,
          ),
        onAction &&
          React.createElement(
            "button",
            {
              type: "button",
              className: "inspector-panel__property-section-action",
              onClick: onAction,
            },
            actionLabel,
          ),
        rows.map((row: any) =>
          React.createElement(
            "div",
            { key: row.key, className: "inspector-panel__property-row" },
            React.createElement("span", { className: "inspector-panel__property-key" }, row.key),
            React.createElement(
              "span",
              { className: "inspector-panel__property-value" },
              row.value,
            ),
          ),
        ),
      );
    return IP;
  })(),
  Sparkline: React.forwardRef(
    ({ _data, _width, _height, _color, _area, label, className = "", ...props }: any, ref: any) =>
      React.createElement("div", {
        ref,
        className: ["sparkline", className].filter(Boolean).join(" "),
        role: "img",
        "aria-label": label ?? "trend sparkline",
        "data-testid": "sparkline",
        ...props,
      }),
  ),
  KeyValueEditor: React.forwardRef(
    (
      {
        rows = [],
        onChange,
        _datatypeColumn,
        _datatypes,
        disabled,
        keyPlaceholder = "Key",
        valuePlaceholder = "Value",
        addLabel = "Add row",
        className = "",
        ...props
      }: any,
      ref: any,
    ) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["key-value-editor", className].filter(Boolean).join(" "),
          "data-testid": "key-value-editor",
          ...props,
        },
        rows.map((row: any) =>
          React.createElement(
            "div",
            { key: row.id, className: "key-value-row", "data-testid": `key-value-row-${row.id}` },
            React.createElement("input", {
              className: "key-value-row__key",
              "data-testid": `key-input-${row.id}`,
              placeholder: keyPlaceholder,
              value: row.key,
              disabled,
              onChange: (e: any) =>
                onChange?.(
                  rows.map((r: any) => (r.id === row.id ? { ...r, key: e.target.value } : r)),
                ),
            }),
            React.createElement("input", {
              className: "key-value-row__value",
              "data-testid": `value-input-${row.id}`,
              placeholder: valuePlaceholder,
              value: row.value,
              disabled,
              onChange: (e: any) =>
                onChange?.(
                  rows.map((r: any) => (r.id === row.id ? { ...r, value: e.target.value } : r)),
                ),
            }),
            React.createElement(
              "button",
              {
                type: "button",
                "data-testid": `remove-row-${row.id}`,
                "aria-label": "Remove row",
                disabled,
                onClick: () => onChange?.(rows.filter((r: any) => r.id !== row.id)),
              },
              "✕",
            ),
          ),
        ),
        React.createElement(
          "button",
          {
            type: "button",
            className: "key-value-editor__add",
            "data-testid": "add-row-btn",
            disabled,
            onClick: () =>
              onChange?.([...rows, { id: `kv-${rows.length + 1}`, key: "", value: "" }]),
          },
          addLabel,
        ),
      ),
  ),
  ConfirmDialog: React.forwardRef(
    (
      {
        isOpen,
        onClose,
        onConfirm,
        title,
        message,
        confirmLabel = "Confirm",
        cancelLabel = "Cancel",
        variant = "primary",
        ...props
      }: any,
      ref: any,
    ) => {
      if (!isOpen) return null;
      // Like the real Modal, only a click on the backdrop itself closes it.
      const handleBackdropClick = (e: React.MouseEvent) => {
        if (e.target === e.currentTarget) onClose();
      };
      return React.createElement(
        "div",
        { className: "modal-backdrop", onClick: handleBackdropClick, ...props, ref },
        React.createElement(
          "div",
          { className: "modal", role: "dialog", "aria-modal": "true" },
          React.createElement(
            "div",
            { className: "modal__header" },
            React.createElement("div", { className: "modal__title" }, title),
            React.createElement(
              "button",
              { className: "modal__close", onClick: onClose, "aria-label": "Close" },
              "✕",
            ),
          ),
          React.createElement("div", { className: "modal__body" }, message),
          React.createElement(
            "div",
            { className: "modal__footer" },
            React.createElement(
              "button",
              { className: "btn btn--ghost", onClick: onClose },
              cancelLabel,
            ),
            React.createElement(
              "button",
              { className: `btn btn--${variant}`, onClick: onConfirm },
              confirmLabel,
            ),
          ),
        ),
      );
    },
  ),
  Drawer: React.forwardRef(({ isOpen, onClose, title, children, ...props }: any, ref: any) => {
    // As Heimdall's: every open drawer closes on Escape, from a document listener
    React.useEffect(() => {
      if (!isOpen) return;
      const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
      document.addEventListener("keydown", onKey);
      return () => document.removeEventListener("keydown", onKey);
    }, [isOpen, onClose]);
    if (!isOpen) return null;
    const handleBackdropClick = (e: React.MouseEvent) => {
      if (e.target === e.currentTarget) {
        onClose();
      }
    };
    return React.createElement(
      "div",
      { className: "drawer-backdrop", onClick: handleBackdropClick },
      React.createElement(
        "div",
        {
          className: ["drawer", "drawer--right", ...(props.className?.split(" ") || [])]
            .filter(Boolean)
            .join(" "),
          role: "dialog",
          "aria-modal": "true",
          ref,
          ...props,
        },
        title &&
          React.createElement(
            "div",
            { className: "drawer-head" },
            React.createElement("h2", { className: "title" }, title),
            React.createElement(
              "button",
              {
                className: "drawer-close",
                onClick: onClose,
                "aria-label": "Close drawer",
                type: "button",
              },
              React.createElement("span", {}, "✕"),
            ),
          ),
        React.createElement("div", { className: "drawer-body" }, children),
      ),
    );
  }),
  Chip: React.forwardRef(
    (
      { variant = "neutral", form = "default", className = "", children, ...props }: any,
      ref: any,
    ) =>
      React.createElement(
        "span",
        {
          ref,
          className: ["chip", `chip--${variant}`, `chip--${form}`, className]
            .filter(Boolean)
            .join(" "),
          ...props,
        },
        (form === "default" || form === "env") &&
          React.createElement("span", { className: "chip__dot" }),
        children,
      ),
  ),
  Badge: React.forwardRef(
    ({ color = "neutral", className = "", children, ...props }: any, ref: any) =>
      React.createElement(
        "span",
        {
          ref,
          className: ["badge", `badge--${color}`, className].filter(Boolean).join(" "),
          ...props,
        },
        children,
      ),
  ),
  StatusBadge: React.forwardRef(
    ({ color = "neutral", className = "", children, ...props }: any, ref: any) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["status-badge", `status-badge--${color}`, className]
            .filter(Boolean)
            .join(" "),
          ...props,
        },
        children,
      ),
  ),
  Panel: React.forwardRef(
    (
      {
        title,
        subtitle,
        headerAction,
        footer,
        children,
        bordered = false,
        className = "",
        ...props
      }: any,
      ref: any,
    ) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["panel", bordered && "panel--bordered", className].filter(Boolean).join(" "),
          ...props,
        },
        title &&
          React.createElement(
            "div",
            { className: "panel__header" },
            React.createElement("div", { className: "panel__title" }, title),
            subtitle && React.createElement("div", { className: "panel__subtitle" }, subtitle),
          ),
        headerAction &&
          React.createElement("div", { className: "panel__header-action" }, headerAction),
        React.createElement("div", { className: "panel__body" }, children),
        footer && React.createElement("div", { className: "panel__footer" }, footer),
      ),
  ),
  StatTile: React.forwardRef(
    (
      {
        label,
        value,
        delta,
        meta,
        metaIcon: _metaIcon,
        color = "cyan",
        className = "",
        ...props
      }: any,
      ref: any,
    ) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["stat-tile", `stat-tile--${color}`, className].filter(Boolean).join(" "),
          ...props,
        },
        React.createElement("div", { className: "stat-tile__label" }, label),
        React.createElement("div", { className: "stat-tile__value" }, value),
        delta &&
          React.createElement(
            "div",
            { className: "stat-tile__meta" },
            React.createElement(
              "span",
              { className: `stat-tile__delta stat-tile__delta--${delta.direction || "up"}` },
              delta.direction === "down" ? "−" : "+",
              Math.abs(delta.value),
            ),
            delta.label &&
              React.createElement("span", { className: "stat-tile__label-secondary" }, delta.label),
          ),
        // As the real tile: its meta line in the footer
        meta && React.createElement("span", { className: "stat-tile__meta-text" }, meta),
      ),
  ),
  TabBar: React.forwardRef(
    ({ tabs, activeTabId, onSelectTab, className = "", ...props }: any, ref: any) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["tabbar", className].filter(Boolean).join(" "),
          role: "tablist",
          ...props,
        },
        tabs.map((tab: any) =>
          React.createElement(
            "button",
            {
              key: tab.id,
              className: ["tab", activeTabId === tab.id ? "active" : ""].filter(Boolean).join(" "),
              onClick: () => onSelectTab(tab.id),
              role: "tab",
              "aria-selected": activeTabId === tab.id,
              "data-count": tab.count,
            },
            tab.label,
          ),
        ),
      ),
  ),
  Table: React.forwardRef(
    (
      {
        columns = [],
        data = [],
        rowKey = "id",
        selectable = false,
        selectedRows = [],
        onSelectRows,
        onRowClick,
        onSort,
        emptyState,
        className = "",
        ...props
      }: any,
      ref: any,
    ) => {
      // Mirror Heimdall's header sort cycle (asc → desc → none); it reports
      // sorts through onSort and never reorders `data` itself.
      const [sortState, setSortState] = React.useState<{ key: string | null; dir: string }>({
        key: null,
        dir: "asc",
      });
      const handleSort = (key: string) => {
        let next: { key: string | null; dir: string };
        if (sortState.key !== key) next = { key, dir: "asc" };
        else if (sortState.dir === "asc") next = { key, dir: "desc" };
        else next = { key: null, dir: "asc" };
        setSortState(next);
        onSort?.(key, next.key === null ? null : next.dir);
      };
      const getRowKey = (row: any, index: number) => {
        if (typeof rowKey === "function") {
          return rowKey(row, index);
        }
        return row[rowKey];
      };

      const allSelected = data.length > 0 && selectedRows.length === data.length;
      const someSelected = selectedRows.length > 0 && selectedRows.length < data.length;

      return React.createElement(
        "table",
        {
          ref,
          className: ["table", className].filter(Boolean).join(" "),
          ...props,
        },
        React.createElement(
          "thead",
          { className: "table__head" },
          React.createElement(
            "tr",
            { className: "table__row" },
            selectable &&
              React.createElement(
                "th",
                { className: "table__header table__header--checkbox", style: { width: "30px" } },
                React.createElement("input", {
                  type: "checkbox",
                  className: "table__checkbox table__checkbox--header",
                  checked: allSelected,
                  ref: (el: any) => {
                    if (el) el.indeterminate = someSelected;
                  },
                  onChange: () => {
                    if (allSelected || someSelected) {
                      onSelectRows?.([]);
                    } else {
                      onSelectRows?.(data.map((r: any) => getRowKey(r, 0)));
                    }
                  },
                  "aria-label": "Select all",
                }),
              ),
            columns.map((column: any) =>
              React.createElement(
                "th",
                {
                  key: String(column.key),
                  className: `table__header ${column.sortable ? "table__header--sortable" : ""}`,
                  style: { width: column.width },
                  onClick: column.sortable ? () => handleSort(String(column.key)) : undefined,
                },
                column.label,
              ),
            ),
          ),
        ),
        React.createElement(
          "tbody",
          { className: "table__body" },
          data.length === 0 &&
            emptyState &&
            React.createElement(
              "tr",
              { className: "table__row" },
              React.createElement(
                "td",
                {
                  className: "table__cell table__cell--empty",
                  colSpan: columns.length + (selectable ? 1 : 0),
                },
                emptyState,
              ),
            ),
          data.map((row: any, index: number) => {
            const rowKeyValue = getRowKey(row, index);
            return React.createElement(
              "tr",
              {
                key: rowKeyValue,
                "data-row-key": rowKeyValue,
                className: `table__row ${selectedRows.includes(rowKeyValue) ? "table__row--selected" : ""}`,
                onClick: () => onRowClick?.(row, rowKeyValue),
              },
              selectable &&
                React.createElement(
                  "td",
                  { className: "table__cell table__cell--checkbox" },
                  React.createElement("input", {
                    type: "checkbox",
                    className: "table__checkbox",
                    checked: selectedRows.includes(rowKeyValue),
                    onChange: (e: any) => {
                      e.stopPropagation();
                      const next = selectedRows.includes(rowKeyValue)
                        ? selectedRows.filter((k: any) => k !== rowKeyValue)
                        : [...selectedRows, rowKeyValue];
                      onSelectRows?.(next);
                    },
                    "aria-label": `Select row ${rowKeyValue}`,
                  }),
                ),
              columns.map((column: any) =>
                React.createElement(
                  "td",
                  { key: `${rowKeyValue}-${String(column.key)}`, className: "table__cell" },
                  column.render
                    ? column.render(row[column.key as keyof typeof row], row, index)
                    : row[column.key as keyof typeof row],
                ),
              ),
            );
          }),
        ),
      );
    },
  ) as any,
  StatGrid: React.forwardRef(({ columns = 4, children, className = "", ...props }: any, ref: any) =>
    React.createElement(
      "div",
      {
        ref,
        className: ["stat-grid", className].filter(Boolean).join(" "),
        style: {
          display: "grid",
          gridTemplateColumns: `repeat(${columns}, 1fr)`,
          gap: "14px",
          ...props.style,
        },
        ...props,
      },
      children,
    ),
  ),
  Sidebar: ({ children, onCollapse, ..._props }: any) =>
    React.createElement("div", { "data-testid": "heimdall-sidebar" }, [
      React.createElement(
        "button",
        { key: "toggle", title: "toggle sidebar", onClick: onCollapse },
        "Toggle",
      ),
      children,
    ]),
  Topbar: ({ children, ..._props }: any) => React.createElement("div", {}, children),
  Titlebar: ({ children, ..._props }: any) => React.createElement("div", {}, children),
  Statusbar: ({ children, ..._props }: any) => React.createElement("div", {}, children),
  CommandPalette: ({ children, ..._props }: any) =>
    React.createElement("div", { "data-testid": "heimdall-command-palette" }, children),
  Icon: ({ name, ...props }: any) =>
    React.createElement("span", { "data-icon": name, ...props }, name),
  // The two observability components keep Heimdall's text and aria-label contract: a
  // clickable node is a button, the head entry carries a "head" chip, a transition reads "from → to".
  LineageRail: ({ nodes, wrap: _wrap, "aria-label": ariaLabel, ...props }: any) =>
    nodes.length === 0
      ? null
      : React.createElement(
          "div",
          {
            role: "list",
            "aria-label": ariaLabel ?? `Lineage: ${nodes.map((n: any) => n.label).join(" → ")}`,
            ...props,
          },
          nodes.map((node: any, i: number) =>
            React.createElement(
              "span",
              {
                key: i,
                role: "listitem",
                "aria-current": i === 0 ? "step" : undefined,
                tabIndex: node.onClick ? 0 : undefined,
                onClick: node.onClick,
              },
              node.label,
            ),
          ),
        ),
  VersionTimeline: ({ entries, emptyState = "No versions available", ...props }: any) =>
    React.createElement(
      "div",
      props,
      entries.length === 0
        ? React.createElement("div", null, emptyState)
        : entries.map((entry: any) =>
            React.createElement(
              "div",
              { key: entry.id, "data-entry-id": entry.id },
              React.createElement("span", null, entry.label),
              entry.head && React.createElement("span", null, "head"),
              entry.headline && React.createElement("div", null, entry.headline),
              entry.transition &&
                React.createElement(
                  "div",
                  null,
                  React.createElement("span", null, entry.transition.from),
                  " → ",
                  React.createElement("span", null, entry.transition.to),
                ),
            ),
          ),
    ),
  NavItem: ({ _icon, label, active = false, ...props }: any) =>
    React.createElement(
      "div",
      {
        className: ["nav-item", active && "nav-item--active"].filter(Boolean).join(" "),
        "aria-current": active ? "page" : undefined,
        ...props,
      },
      label,
    ),
  Field: React.forwardRef(
    (
      {
        label,
        htmlFor,
        required = false,
        error,
        errorId,
        hint,
        children,
        className = "",
        ...props
      }: any,
      ref: any,
    ) =>
      React.createElement(
        "div",
        {
          className: ["field", error && "field--error", className].filter(Boolean).join(" "),
          ref,
          ...props,
        },
        label &&
          React.createElement(
            "label",
            { className: "field__label", htmlFor },
            React.createElement(
              "span",
              {},
              label,
              required && React.createElement("span", { className: "field__required" }, "*"),
            ),
          ),
        children,
        error && React.createElement("div", { className: "field__error", id: errorId }, error),
        hint && React.createElement("div", { className: "field__hint" }, hint),
      ),
  ),
  NumberInput: React.forwardRef(
    ({ mono = false, error = false, className = "", ...props }: any, ref: any) =>
      React.createElement("input", {
        ref,
        type: "number",
        className: [
          "number-input",
          mono && "number-input--mono",
          error && "number-input--error",
          className,
        ]
          .filter(Boolean)
          .join(" "),
        ...props,
      }),
  ),
  TriState: React.forwardRef(
    (
      { indeterminate = false, checked = false, onChange, className = "", ...props }: any,
      ref: any,
    ) =>
      React.createElement("input", {
        ref,
        type: "checkbox",
        checked: !indeterminate && checked,
        "aria-checked": indeterminate ? "mixed" : !!checked,
        className: [
          "tri-state",
          indeterminate && "tri-state--indeterminate",
          checked && "tri-state--checked",
          className,
        ]
          .filter(Boolean)
          .join(" "),
        onChange: (e: any) => {
          let newState;
          if (indeterminate) {
            newState = true;
          } else if (checked) {
            newState = null;
          } else {
            newState = true;
          }
          onChange?.({ ...e, target: { ...e.target, checked: newState } });
        },
        ...props,
      }),
  ),
  PageHeader: React.forwardRef(
    ({ eyebrow, title, subtitle, idChip, actions, className = "", ...props }: any, ref: any) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["page-header", className].filter(Boolean).join(" "),
          role: "banner",
          "data-testid": "page-header",
          ...props,
        },
        eyebrow && React.createElement("div", { className: "page-header__eyebrow" }, eyebrow),
        title && React.createElement("h1", { className: "page-header__title" }, title),
        subtitle && React.createElement("div", { className: "page-header__subtitle" }, subtitle),
        idChip && React.createElement("div", { className: "page-header__id-chip" }, idChip),
        actions && React.createElement("div", { className: "page-header__actions" }, actions),
      ),
  ),
  ActivityTimeline: ({ events = [], emptyState, className = "", ...props }: any) =>
    React.createElement(
      "div",
      {
        className: ["activity-timeline", className].filter(Boolean).join(" "),
        "data-testid": "activity-timeline",
        ...props,
      },
      events.length > 0
        ? events.map((event: any, index: number) =>
            React.createElement(
              "div",
              { key: index, className: "activity-timeline__item" },
              event.label || event.type,
            ),
          )
        : emptyState &&
            React.createElement("div", { className: "activity-timeline__empty" }, emptyState),
    ),
  GraphCanvas: ({ nodes = [], edges = [], className = "", ...props }: any) =>
    React.createElement(
      "div",
      {
        className: ["graph-canvas", className].filter(Boolean).join(" "),
        "data-testid": "graph-canvas",
        ...props,
      },
      `Graph with ${nodes.length} nodes and ${edges.length} edges`,
    ),
  GraphInspector: ({ node, className = "", ...props }: any) =>
    React.createElement(
      "div",
      {
        className: ["graph-inspector", className].filter(Boolean).join(" "),
        "data-testid": "graph-inspector",
        ...props,
      },
      node ? `Inspector for ${node.id}` : "No node selected",
    ),
  SplitPane: React.forwardRef(
    ({ direction = "horizontal", first, second, className = "", ...props }: any, ref: any) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["split-pane", `split-pane--${direction}`, className]
            .filter(Boolean)
            .join(" "),
          ...props,
        },
        React.createElement("div", { className: "split-pane__first" }, first),
        second != null && React.createElement("div", { className: "split-pane__second" }, second),
      ),
  ),
  FilterBar: React.forwardRef(
    (
      {
        filters = [],
        onSearchChange,
        onFilterRemove,
        searchPlaceholder = "Search…",
        children,
        showingCount: _showingCount,
        totalCount: _totalCount,
        className = "",
        ...props
      }: any,
      ref: any,
    ) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["filterbar", className].filter(Boolean).join(" "),
          role: "search",
          ...props,
        },
        React.createElement("input", {
          type: "text",
          "aria-label": "Search",
          placeholder: searchPlaceholder,
          onChange: (e: any) => onSearchChange?.(e.target.value),
          "data-testid": "schema-search-input",
        }),
        filters.length > 0 &&
          React.createElement(
            "div",
            { className: "filterbar__chips" },
            filters.map((filter: any) =>
              React.createElement(
                "span",
                { key: filter.id, className: "filterbar__chip" },
                filter.label,
                React.createElement("button", { onClick: () => onFilterRemove?.(filter.id) }, "✕"),
              ),
            ),
          ),
        children,
      ),
  ),
  KVGrid: React.forwardRef(({ rows = [], className = "", ...props }: any, ref: any) =>
    React.createElement(
      "dl",
      { ref, className: ["kv-grid", className].filter(Boolean).join(" "), ...props },
      rows.flatMap((row: any) => [
        React.createElement("dt", { key: `${row.key}-k` }, row.key),
        React.createElement("dd", { key: `${row.key}-v` }, row.value),
      ]),
    ),
  ),
  VersionPill: React.forwardRef(({ children, className = "", ...props }: any, ref: any) =>
    React.createElement(
      "span",
      { ref, className: ["version-pill", className].filter(Boolean).join(" "), ...props },
      children,
    ),
  ),
  ProgressBar: ({ percent, color = "emerald", height: _h, label, className = "", ...props }: any) =>
    React.createElement("div", {
      className: ["progress-bar", `progress-bar--${color}`, className].filter(Boolean).join(" "),
      role: "progressbar",
      "aria-valuenow": percent,
      "aria-valuemin": 0,
      "aria-valuemax": 100,
      "aria-label": label,
      ...props,
    }),
  AlertStrip: ({ alerts = [], onDismiss: _onDismiss, className = "", ...props }: any) =>
    alerts.length === 0
      ? null
      : React.createElement(
          "div",
          { className: ["alert-strip", className].filter(Boolean).join(" "), ...props },
          alerts.map((alert: any) =>
            React.createElement(
              "div",
              {
                key: alert.id,
                className: `alert-strip__item alert-strip__item--${alert.severity}`,
              },
              alert.message,
            ),
          ),
        ),
  FormCallout: ({ variant = "info", icon: _icon, children, className = "", ...props }: any) =>
    React.createElement(
      "div",
      {
        className: ["form-callout", `form-callout--${variant}`, className]
          .filter(Boolean)
          .join(" "),
        role: variant === "warn" || variant === "error" ? "alert" : "note",
        "data-testid": "form-callout",
        ...props,
      },
      children,
    ),
  RowMenu: React.forwardRef(
    ({ actions = [], onAction, triggerLabel = "Menu", className = "", ...props }: any, ref: any) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["row-menu", className].filter(Boolean).join(" "),
          ...props,
        },
        React.createElement(
          "button",
          {
            className: "row-menu__trigger",
            type: "button",
            "aria-label": triggerLabel,
            onClick: (e: any) => e.stopPropagation(),
          },
          "⋮",
        ),
        actions
          .filter((a: any) => a.type !== "separator")
          .map((action: any) =>
            React.createElement(
              "button",
              {
                key: action.id,
                className: ["row-menu__item", action.danger && "row-menu__item--danger"]
                  .filter(Boolean)
                  .join(" "),
                type: "button",
                "data-action": action.id,
                onClick: (e: any) => {
                  e.stopPropagation();
                  onAction?.(action.id);
                },
              },
              action.label,
            ),
          ),
      ),
  ),
  HierarchyTree: React.forwardRef(({ children, className = "", ...props }: any, ref: any) =>
    React.createElement(
      "div",
      { ref, className: ["hierarchy-tree", className].filter(Boolean).join(" "), ...props },
      children,
    ),
  ),
  HierarchyRow: React.forwardRef(
    (
      {
        depth = 0,
        domain,
        kind,
        label,
        _description,
        meta,
        selected,
        onSelect,
        className = "",
        ...props
      }: any,
      ref: any,
    ) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["hierarchy-row", selected && "hierarchy-row--selected", className]
            .filter(Boolean)
            .join(" "),
          "data-depth": depth,
          "data-domain": domain,
          "data-kind": kind,
          role: onSelect ? "button" : undefined,
          "aria-pressed": onSelect ? !!selected : undefined,
          onClick: onSelect,
          ...props,
        },
        React.createElement("span", { className: "hierarchy-row__label" }, label),
        meta && React.createElement("span", { className: "hierarchy-row__meta" }, meta),
      ),
  ),
  // A folded pane's rail (#1665): the expand button, the marks as a vertical toolbar in
  // position order (each a button calling onMarkClick, else onExpand), the position label.
  PaneRail: React.forwardRef(
    (
      {
        label,
        onExpand,
        marks = [],
        selectedPosition,
        positionLabel,
        shortcut,
        side = "left",
        expandLabel,
        mapLabel,
        onMarkClick,
        onMarkHover,
        onMarkLeave,
        className = "",
        ...props
      }: any,
      ref: any,
    ) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["pane-rail", `pane-rail--${side}`, className].filter(Boolean).join(" "),
          "data-selected-position": selectedPosition,
          // As the real rail: a click anywhere a mark doesn't handle expands the pane.
          onClick: (event: any) => {
            const mark = event.target.closest?.("[data-mark-id]");
            if (mark && onMarkClick) onMarkClick(mark.dataset.markId);
            else onExpand();
          },
          ...props,
        },
        React.createElement(
          "button",
          {
            type: "button",
            className: "pane-rail__expand",
            "aria-label": expandLabel ?? `Expand ${label}`,
            "aria-expanded": false,
            "aria-keyshortcuts": shortcut,
          },
          "›",
        ),
        React.createElement(
          "div",
          {
            className: "pane-rail__marks",
            role: "toolbar",
            "aria-orientation": "vertical",
            "aria-label": mapLabel ?? `${label} map`,
          },
          [...marks]
            .map((mark: any, index: number) => ({ mark, index }))
            .sort((a: any, b: any) => a.mark.position - b.mark.position || a.index - b.index)
            .map(({ mark, index }: any) =>
              React.createElement("button", {
                key: `${mark.id}-${index}`,
                type: "button",
                className: `pane-rail__mark pane-rail__mark--${mark.tone ?? "neutral"}`,
                "aria-label": mark.label,
                "data-mark-id": mark.id,
                onMouseEnter: (event: any) => onMarkHover?.(mark.id, event.currentTarget),
                onMouseLeave: () => onMarkLeave?.(mark.id),
              }),
            ),
        ),
        positionLabel &&
          React.createElement("span", { className: "pane-rail__position" }, positionLabel),
        React.createElement("span", { className: "pane-rail__label" }, label),
        shortcut && React.createElement("kbd", { className: "pane-rail__key" }, shortcut),
      ),
  ),
  // A line diff: one row per line, its type as a class and data attribute.
  SideBySideDiff: ({ lines = [], className = "", ...props }: any) =>
    React.createElement(
      "div",
      { className: ["side-by-side-diff", className].filter(Boolean).join(" "), ...props },
      lines.length === 0
        ? React.createElement(
            "div",
            { className: "side-by-side-diff__empty" },
            "No changes between these versions",
          )
        : lines.map((line: any, i: number) =>
            React.createElement(
              "div",
              {
                key: i,
                className: `side-by-side-diff__row side-by-side-diff__row--${line.type}`,
                "data-line-type": line.type,
              },
              line.content,
            ),
          ),
    ),
  SegmentedControl: React.forwardRef(
    ({ value, onChange, options = [], className = "", disabled, ...props }: any, ref: any) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["segmented-control", className].filter(Boolean).join(" "),
          role: "radiogroup",
          ...props,
        },
        options.map((option: any) =>
          React.createElement(
            "button",
            {
              key: option.value,
              type: "button",
              role: "radio",
              "aria-checked": value === option.value,
              className: [
                "segmented-control__option",
                value === option.value ? "segmented-control__option--active" : "",
              ]
                .filter(Boolean)
                .join(" "),
              "data-testid": `status-filter-${option.value}`,
              "data-active": value === option.value,
              disabled: !!(disabled || option.disabled),
              onClick: () => onChange?.(option.value),
            },
            option.label,
          ),
        ),
      ),
  ),
  ConfigTile: React.forwardRef(
    (
      { icon, title, description, summary = [], onClick, className = "", ...props }: any,
      ref: any,
    ) =>
      React.createElement(
        "button",
        {
          ref,
          type: "button",
          className: ["config-tile", className].filter(Boolean).join(" "),
          onClick,
          ...props,
        },
        React.createElement("div", { className: "config-tile__icon", "data-icon": icon }),
        React.createElement("div", { className: "config-tile__title" }, title),
        React.createElement("div", { className: "config-tile__description" }, description),
        React.createElement(
          "dl",
          { className: "config-tile__summary" },
          summary.flatMap((item: any) => [
            React.createElement("dt", { key: `${item.label}-k` }, item.label),
            React.createElement("dd", { key: `${item.label}-v` }, item.value),
          ]),
        ),
      ),
  ),
  WorkspaceSwitcherDialog: React.forwardRef(
    (
      {
        isOpen,
        _onClose,
        current,
        recent = [],
        onOpenFolder,
        onNewWorkspace,
        onCloneFromGit,
        onPickRecent,
        ...props
      }: any,
      ref: any,
    ) => {
      if (!isOpen) return null;
      return React.createElement(
        "div",
        { ref, "data-testid": "workspace-switcher-dialog", role: "dialog", ...props },
        current &&
          React.createElement(
            "button",
            {
              "data-testid": "workspace-use-default-tile",
              onClick: () => onPickRecent?.(current),
            },
            current.name,
          ),
        React.createElement(
          "button",
          { "data-testid": "workspace-open-folder-tile", onClick: onOpenFolder },
          "Open folder…",
        ),
        React.createElement(
          "button",
          { "data-testid": "workspace-new-workspace-tile", onClick: onNewWorkspace },
          "New workspace…",
        ),
        React.createElement(
          "button",
          { "data-testid": "workspace-clone-git-tile", onClick: onCloneFromGit },
          "Clone from git…",
        ),
        recent
          .filter((w: any) => !current || w.id !== current.id)
          .map((workspace: any) =>
            React.createElement(
              "button",
              {
                key: workspace.id,
                "data-testid": `workspace-recent-${workspace.id}`,
                onClick: () => onPickRecent?.(workspace),
              },
              workspace.name,
            ),
          ),
      );
    },
  ),
  QuickAccessGrid: React.forwardRef(
    ({ tiles = [], onAction, _columns = 3, className = "", ...props }: any, ref: any) =>
      React.createElement(
        "div",
        {
          ref,
          className: ["quick-access-grid", className].filter(Boolean).join(" "),
          ...props,
        },
        tiles.map((tile: any) =>
          React.createElement(
            "button",
            {
              key: tile.id,
              type: "button",
              className: "quick-access-tile",
              "data-testid": `quick-access-${tile.id}`,
              onClick: () => onAction?.(tile.id),
            },
            React.createElement("span", { "data-icon": tile.icon }),
            React.createElement("span", { className: "quick-access-tile__title" }, tile.title),
            React.createElement(
              "span",
              { className: "quick-access-tile__description" },
              tile.description,
            ),
          ),
        ),
      ),
  ),
  QuickAccessTile: React.forwardRef(
    ({ icon, title, description, onClick, className = "", ...props }: any, ref: any) =>
      React.createElement(
        "button",
        {
          ref,
          type: "button",
          className: ["quick-access-tile", className].filter(Boolean).join(" "),
          onClick,
          ...props,
        },
        React.createElement("span", { "data-icon": icon }),
        React.createElement("span", { className: "quick-access-tile__title" }, title),
        React.createElement("span", { className: "quick-access-tile__description" }, description),
      ),
  ),
}));

// Mock window.scrollTo to avoid jsdom "Not implemented" errors
window.scrollTo = vi.fn() as unknown as typeof window.scrollTo;

// Set up a mock clipboard API for testing - create it at global scope
const mockClipboardWriteText = vi.fn().mockResolvedValue(undefined);
Object.defineProperty(navigator, "clipboard", {
  value: {
    writeText: mockClipboardWriteText,
  },
  configurable: true,
  writable: true,
});
(globalThis as any).__mockClipboardWriteText = mockClipboardWriteText;

// React warnings that mean the rendered UI is wrong. A test that triggers one
// fails, so bugs like duplicate column keys can't pass silently (#1447).
const FAILING_REACT_WARNINGS = [
  /Encountered two children with the same key/,
  /Each child in a list should have a unique "key" prop/,
  /Cannot update a component .* while rendering a different component/,
];
let reactWarnings: string[] = [];
let originalConsoleError: typeof console.error;

beforeEach(() => {
  reactWarnings = [];
  originalConsoleError = console.error;
  console.error = (...args: unknown[]) => {
    const message = args.map(String).join(" ");
    if (FAILING_REACT_WARNINGS.some((re) => re.test(message))) reactWarnings.push(message);
    originalConsoleError(...args);
  };
});

afterEach(() => {
  cleanup();
  console.error = originalConsoleError;
  if (reactWarnings.length > 0) {
    const first = reactWarnings[0].slice(0, 300);
    throw new Error(`React logged ${reactWarnings.length} render warning(s): ${first}`);
  }
});

beforeEach(() => {
  document.body.innerHTML = "";
  const root = document.createElement("div");
  root.setAttribute("id", "root");
  document.body.appendChild(root);
});

Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: vi.fn().mockImplementation((query) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

(global as any).IntersectionObserver = class IntersectionObserver {
  root: Element | Document | null = null;
  rootMargin = "";
  thresholds: number[] = [];
  constructor(_callback: IntersectionObserverCallback, _options?: IntersectionObserverInit) {}
  observe(_target: Element): void {}
  unobserve(_target: Element): void {}
  disconnect(): void {}
  takeRecords(): IntersectionObserverEntry[] {
    return [];
  }
};

global.ResizeObserver = class ResizeObserver {
  constructor(_callback: ResizeObserverCallback) {}
  observe(_target: Element, _options?: ResizeObserverOptions) {}
  unobserve(_target: Element) {}
  disconnect() {}
};

// Mock TanStack Router to provide synchronous rendering in tests
vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return {
    ...actual,
    useNavigate: () => vi.fn(),
    useRouter: () => ({
      state: { status: "idle" },
      navigate: vi.fn(),
    }),
    useRouterState: () => ({
      location: { pathname: "/app" },
      status: "idle",
    }),
    useSearch: () => ({}),
    // A plain anchor: the real Link needs a router. Its href is the route with
    // params filled in and an object `search` as the query string.
    Link: React.forwardRef(
      (
        { to, params, search, children, activeProps: _a, inactiveProps: _i, ...props }: any,
        ref: any,
      ) => {
        let href = String(to ?? "");
        for (const [key, value] of Object.entries(params ?? {})) {
          href = href.replace(`$${key}`, encodeURIComponent(String(value)));
        }
        const query =
          search && typeof search === "object"
            ? new URLSearchParams(
                Object.entries(search).filter(([, v]) => v !== undefined) as [string, string][],
              ).toString()
            : "";
        return React.createElement(
          "a",
          { ref, href: query ? `${href}?${query}` : href, ...props },
          children,
        );
      },
    ),
    useMatch: () => ({
      pathname: "/app",
      params: {},
      search: {},
    }),
  };
});
