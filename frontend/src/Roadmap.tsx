import { useEffect, useState, type FormEvent } from "react";
import { errorMessage } from "./api";
import type { Call } from "./Directory";
import { PageHeading } from "./ui";

type RecordValue = Record<string, unknown>;

export function Roadmap({
  mode,
  call,
}: {
  mode: "meetings" | "notifications" | "assistant" | "search" | "audit";
  call: Call;
}) {
  const [items, setItems] = useState<RecordValue[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [answer, setAnswer] = useState("");
  const [conversationId, setConversationId] = useState<number | null>(null);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const path =
        mode === "meetings"
          ? "/meetings"
          : mode === "notifications"
            ? "/notifications"
            : mode === "assistant"
              ? "/ai/conversations"
              : mode === "audit"
                ? "/audit"
                : null;
      if (path) setItems((await call(path)) as RecordValue[]);
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, [mode]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    if (mode === "search") {
      const query = String(form.get("query") || "").trim();
      if (!query) return;
      setLoading(true);
      setError("");
      try {
        setItems(
          (await call(
            `/search?q=${encodeURIComponent(query)}`,
          )) as RecordValue[],
        );
      } catch (cause) {
        setError(errorMessage(cause));
      } finally {
        setLoading(false);
      }
      return;
    }
    if (mode === "assistant") {
      const question = String(form.get("question") || "").trim();
      if (!question) return;
      setError("");
      try {
        let id = conversationId;
        if (!id) {
          const conversation = (await call("/ai/conversations", "POST", {
            title: "NexaWork Assistant",
          })) as RecordValue;
          id = Number(conversation.id);
          setConversationId(id);
        }
        const messages = (await call(
          `/ai/conversations/${id}/messages`,
          "POST",
          { content: question },
        )) as RecordValue[];
        setAnswer(String(messages.at(-1)?.content || ""));
      } catch (cause) {
        setError(errorMessage(cause));
      }
    }
  }

  const title =
    mode === "meetings"
      ? "Meetings."
      : mode === "notifications"
        ? "Notifications."
        : mode === "assistant"
          ? "NexaWork Assistant."
          : mode === "search"
            ? "Workspace search."
            : "Audit log.";

  return (
    <>
      <PageHeading
        eyebrow="WORKSPACE"
        title={title}
        description={
          mode === "search"
            ? "Search organization resources you are authorized to access."
            : "Workspace information from the NexaWork API."
        }
      />
      {(mode === "search" || mode === "assistant") && (
        <form className="data-form" onSubmit={submit}>
          <fieldset>
            {mode === "search" ? (
              <label>
                Search
                <input name="query" minLength={2} maxLength={200} required />
              </label>
            ) : (
              <label>
                Ask the assistant
                <textarea name="question" maxLength={10000} required />
              </label>
            )}
            <div className="form-actions">
              <button className="primary" type="submit">
                {mode === "search" ? "Search" : "Ask"}
              </button>
            </div>
          </fieldset>
        </form>
      )}
      {answer && mode === "assistant" && (
        <section className="panel">
          <h2>Assistant</h2>
          <p>{answer}</p>
        </section>
      )}
      {error && (
        <div className="notice error" role="alert">
          {error}
        </div>
      )}
      {loading ? (
        <p className="loading" role="status">
          Loading…
        </p>
      ) : (
        <section className="panel">
          {items.length ? (
            <div className="table-wrap">
              <table>
                <tbody>
                  {items.map((item) => (
                    <tr key={String(item.id)}>
                      <td>
                        <strong>
                          {String(
                            item.title || item.name || item.action || "Item",
                          )}
                        </strong>
                        {item.snippet ? (
                          <p className="muted">{String(item.snippet)}</p>
                        ) : item.body ? (
                          <p className="muted">{String(item.body)}</p>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="muted">No results yet.</p>
          )}
        </section>
      )}
    </>
  );
}
