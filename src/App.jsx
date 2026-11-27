import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity, AlertTriangle, ArrowUpRight, Bookmark, BookOpen,
  Check, CheckCircle2, ChevronRight, Clock3, FileText, Files,
  FileUp, Filter, FolderOpen, GitCompareArrows, Home, Loader2,
  Menu, MessageSquareText, Plus, Search,
  Send, ShieldCheck, Sparkles, Trash2, X, LogOut
} from "lucide-react";
import { api } from "./services/api";
import { isSupabaseConfigured, supabase } from "./services/supabase";
import "./App.css";

const CATEGORY_OPTIONS = [
  "General",
  "Academic",
  "Career",
  "Projects",
  "Policy",
  "Legal",
  "Research",
];

function getFileColor(fileType = "") {
  const type = fileType.toLowerCase();
  if (type === "pdf") return "purple";
  if (type === "docx") return "orange";
  if (type === "txt") return "green";
  return "blue";
}

function formatBytes(bytes = 0) {
  if (!bytes) return "—";
  return bytes > 1024 * 1024
    ? `${(bytes / (1024 * 1024)).toFixed(1)} MB`
    : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function formatTimestamp(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString.endsWith("Z") ? isoString : `${isoString}Z`);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function getActivityIcon(action = "") {
  const lower = action.toLowerCase();
  if (lower.includes("upload")) return FileUp;
  if (lower.includes("question")) return MessageSquareText;
  if (lower.includes("compar")) return GitCompareArrows;
  if (lower.includes("insight")) return Bookmark;
  if (lower.includes("delet")) return Trash2;
  return Activity;
}

function normalizeDoc(doc) {
  return {
    id: doc.id,
    name: doc.filename,
    type: (doc.file_type || "file").toUpperCase(),
    category: doc.category || "General",
    size: formatBytes(doc.file_size),
    date: formatTimestamp(doc.created_at),
    chunkCount: doc.chunk_count || 0,
    color: getFileColor(doc.file_type),
  };
}

function App() {
  const [session, setSession] = useState(null);
  const [authLoading, setAuthLoading] = useState(isSupabaseConfigured);
  const [authError, setAuthError] = useState("");
  const localDevelopment = import.meta.env.DEV && !isSupabaseConfigured;

  useEffect(() => {
    if (!supabase) return undefined;
    let active = true;

    supabase.auth.getSession().then(async ({ data, error }) => {
      if (!active) return;
      if (error) {
        setAuthError(error.message);
        setAuthLoading(false);
        return;
      }
      if (!data.session) {
        setAuthLoading(false);
        return;
      }
      setSession(data.session);
      try {
        await api.getCurrentUser();
      } catch (authError) {
        await supabase.auth.signOut();
        if (active) {
          setSession(null);
          setAuthError(authError.message);
        }
      } finally {
        if (active) setAuthLoading(false);
      }
    }).catch((error) => {
      if (active) {
        setAuthError(error.message);
        setAuthLoading(false);
      }
    });

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      if (active) setSession(nextSession);
    });
    return () => {
      active = false;
      subscription.unsubscribe();
    };
  }, []);

  const handleSignIn = async (email, password) => {
    if (!supabase) return;
    setAuthError("");
    setAuthLoading(true);
    try {
      const { data, error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) {
        setAuthError(error.message);
        return;
      }
      await api.getCurrentUser();
      setSession(data.session);
    } catch (error) {
      let message = error.message;
      try {
        const { error: signOutError } = await supabase.auth.signOut();
        if (signOutError) {
          message = `${message} Sign-out also failed: ${signOutError.message}`;
        }
      } catch (signOutError) {
        message = `${message} Sign-out also failed: ${signOutError.message}`;
      }
      setSession(null);
      setAuthError(message);
    } finally {
      setAuthLoading(false);
    }
  };

  const handleSignOut = async () => {
    if (!supabase) return;
    const { error } = await supabase.auth.signOut();
    if (error) {
      setAuthError(error.message);
      return;
    }
    setSession(null);
  };

  if (localDevelopment) return <Workspace />;
  if (!isSupabaseConfigured) {
    return <AuthPage configurationMissing />;
  }
  if (authLoading) {
    return <AuthPage loading />;
  }
  if (!session) {
    return <AuthPage error={authError} onSignIn={handleSignIn} />;
  }
  return (
    <Workspace
      userEmail={session.user.email || ""}
      onSignOut={handleSignOut}
    />
  );
}

function AuthPage({ configurationMissing = false, loading = false, error = "", onSignIn }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    if (!onSignIn) return;
    setSubmitting(true);
    await onSignIn(email.trim(), password);
    setSubmitting(false);
  };

  return (
    <main className="auth-page">
      <section className="auth-panel">
        <div className="brand auth-brand">
          <div className="brand-icon"><BookOpen size={21} /></div>
          <div>
            <h2>DocuMind<span> AI</span></h2>
            <p>YOUR KNOWLEDGE SPACE</p>
          </div>
        </div>
        {configurationMissing ? (
          <>
            <h1>Authentication setup required</h1>
            <p className="auth-description">
              Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in the Vercel
              environment before opening this private workspace.
            </p>
          </>
        ) : loading ? (
          <div className="auth-loading"><Loader2 size={22} /> Checking your session…</div>
        ) : (
          <>
            <h1>Sign in to your workspace</h1>
            <p className="auth-description">
              This private workspace is limited to its authorized account.
            </p>
            <form className="auth-form" onSubmit={submit}>
              <label htmlFor="auth-email">Email</label>
              <input
                autoComplete="email"
                id="auth-email"
                onChange={(event) => setEmail(event.target.value)}
                required
                type="email"
                value={email}
              />
              <label htmlFor="auth-password">Password</label>
              <input
                autoComplete="current-password"
                id="auth-password"
                onChange={(event) => setPassword(event.target.value)}
                required
                type="password"
                value={password}
              />
              {error && <p className="auth-error" role="alert">{error}</p>}
              <button className="auth-submit" disabled={submitting} type="submit">
                {submitting ? "Signing in…" : "Sign in"}
              </button>
            </form>
          </>
        )}
      </section>
    </main>
  );
}

function Workspace({ userEmail = "", onSignOut }) {
  const [activePage, setActivePage] = useState("Overview");
  const [documents, setDocuments] = useState([]);
  const [activities, setActivities] = useState([]);
  const [saved, setSaved] = useState([]);
  const [overviewStats, setOverviewStats] = useState({
    total_documents: 0,
    questions_asked: 0,
    saved_insights: 0,
  });
  const [systemStatus, setSystemStatus] = useState({
    backendOnline: false,
    aiConfigured: false,
    aiProvider: "",
    aiMessage: "",
    chatModel: "",
    vectorBackend: "",
  });

  const [query, setQuery] = useState("");
  const [askDocFilter, setAskDocFilter] = useState([]);
  const [asking, setAsking] = useState(false);
  const [answer, setAnswer] = useState(null);
  const [checkedActions, setCheckedActions] = useState([]);
  const [expandedSource, setExpandedSource] = useState(0);

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All");
  const [selectedDocs, setSelectedDocs] = useState([]);
  const [compareQuestion, setCompareQuestion] = useState(
    "Compare key requirements, rules, obligations, timelines, and notable differences."
  );
  const [comparing, setComparing] = useState(false);
  const [comparisonResult, setComparisonResult] = useState(null);

  const [mobileOpen, setMobileOpen] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [uploadQueue, setUploadQueue] = useState([]);
  const [uploadCategory, setUploadCategory] = useState("General");
  const [uploading, setUploading] = useState(false);
  const [errorBanner, setErrorBanner] = useState("");
  const fileInput = useRef(null);

  const loadWorkspaceData = useCallback(async () => {
    const [health, overview, docs, insights, activityRows] = await Promise.all([
      api.getHealth(),
      api.getOverview(),
      api.getDocuments(),
      api.getInsights(),
      api.getActivity(),
    ]);
    return { health, overview, docs, insights, activityRows };
  }, []);

  const applyWorkspaceData = useCallback(({ health, overview, docs, insights, activityRows }) => {
    setSystemStatus({
      backendOnline: true,
      aiConfigured: Boolean(health.ai_configured),
      aiProvider: health.ai_provider || "",
      aiMessage: health.ai_message || "",
      chatModel: health.chat_model || "",
      vectorBackend: health.vector_backend || "",
    });
    setOverviewStats({
      total_documents: overview.total_documents ?? docs.length,
      questions_asked: overview.questions_asked ?? 0,
      saved_insights: overview.saved_insights ?? insights.length,
    });
    setDocuments(docs.map(normalizeDoc));
    setSaved(insights);
    setActivities(
      activityRows.map((item) => ({
        id: item.id,
        title: item.action,
        detail: item.description,
        time: formatTimestamp(item.created_at),
        icon: getActivityIcon(item.action),
      }))
    );
    setErrorBanner("");
  }, []);

  const refreshWorkspace = useCallback(async () => {
    try {
      const data = await loadWorkspaceData();
      applyWorkspaceData(data);
    } catch (err) {
      setSystemStatus((prev) => ({ ...prev, backendOnline: false }));
      setErrorBanner(`Unable to reach the DocuMind API (${err.message}).`);
    }
  }, [applyWorkspaceData, loadWorkspaceData]);

  useEffect(() => {
    let active = true;
    loadWorkspaceData()
      .then((data) => {
        if (active) applyWorkspaceData(data);
      })
      .catch((err) => {
        if (active) {
          setSystemStatus((prev) => ({ ...prev, backendOnline: false }));
          setErrorBanner(`Unable to reach the DocuMind API (${err.message}).`);
        }
      });
    return () => {
      active = false;
    };
  }, [applyWorkspaceData, loadWorkspaceData]);

  useEffect(() => {
    const handleEscape = (event) => {
      if (event.key !== "Escape") return;
      if (showUpload && !uploading) setShowUpload(false);
    };

    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [showUpload, uploading]);

  const startNewQuestion = () => {
    setQuery("");
    setAnswer(null);
    setCheckedActions([]);
    setExpandedSource(0);
    setAskDocFilter([]);
    navigate("Ask DocuMind");
  };

  const navigate = (page) => {
    setActivePage(page);
    setMobileOpen(false);
  };

  const handleFiles = (fileList) => {
    const files = Array.from(fileList || []);
    const supported = files.filter((file) => /\.(pdf|docx|txt)$/i.test(file.name));

    if (!supported.length) {
      setErrorBanner("Please select PDF, DOCX, or TXT files.");
      return;
    }

    setUploadQueue((prev) => [
      ...prev,
      ...supported.map((file) => ({
        name: file.name,
        size: formatBytes(file.size),
        file,
      })),
    ]);
    setShowUpload(true);
  };

  const finishUpload = async () => {
    if (!uploadQueue.length || uploading) return;
    setUploading(true);
    setErrorBanner("");
    try {
      for (let index = 0; index < uploadQueue.length; index += 1) {
        await api.uploadDocument(uploadQueue[index].file, uploadCategory);
        setUploadQueue(uploadQueue.slice(index + 1));
      }
      setUploadQueue([]);
      setShowUpload(false);
      await refreshWorkspace();
      navigate("Documents");
    } catch (err) {
      setErrorBanner(err.message || "Document upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const deleteDocument = async (id) => {
    try {
      await api.deleteDocument(id);
      setSelectedDocs((prev) => prev.filter((item) => item !== id));
      setAskDocFilter((prev) => prev.filter((item) => item !== id));
      setComparisonResult(null);
      await refreshWorkspace();
    } catch (err) {
      setErrorBanner(err.message || "Could not delete document.");
    }
  };

  const askQuestion = async () => {
    if (!query.trim() || asking) return;
    setAsking(true);
    setErrorBanner("");
    try {
      const result = await api.ask(
        query.trim(),
        5,
        askDocFilter.length ? askDocFilter : null
      );
      setAnswer(result);
      setCheckedActions([]);
      setExpandedSource(0);
      await refreshWorkspace();
    } catch (err) {
      setErrorBanner(err.message || "Failed to generate answer.");
    } finally {
      setAsking(false);
    }
  };

  const toggleSave = async () => {
    if (!answer) return;
    const existing = saved.find(
      (item) => item.question === answer.question && item.answer === answer.answer
    );
    try {
      if (existing) {
        await api.deleteInsight(existing.id);
      } else {
        await api.saveInsight({
          title: answer.question.slice(0, 120),
          question: answer.question,
          answer: answer.answer,
          sources: answer.sources || [],
          actions: answer.actions || [],
          missing_info: answer.missing_info || "",
          evidence_status: answer.evidence_status || "sufficient",
        });
      }
      await refreshWorkspace();
    } catch (err) {
      setErrorBanner(err.message || "Could not update saved insights.");
    }
  };

  const removeSavedInsight = async (id) => {
    try {
      await api.deleteInsight(id);
      await refreshWorkspace();
    } catch (err) {
      setErrorBanner(err.message || "Could not delete insight.");
    }
  };

  const runComparison = async () => {
    if (selectedDocs.length !== 2 || comparing) return;
    setComparing(true);
    setErrorBanner("");
    try {
      const result = await api.compare(
        selectedDocs,
        compareQuestion.trim() ||
          "Compare key requirements, rules, obligations, timelines, and notable differences."
      );
      setComparisonResult(result);
      await refreshWorkspace();
    } catch (err) {
      setErrorBanner(err.message || "Document comparison failed.");
    } finally {
      setComparing(false);
    }
  };

  const filteredDocuments = documents.filter((doc) => {
    const matchesSearch = doc.name.toLowerCase().includes(search.toLowerCase());
    const matchesCategory = category === "All" || doc.category === category;
    return matchesSearch && matchesCategory;
  });

  const categories = ["All", ...new Set(documents.map((doc) => doc.category))];

  const toggleSelected = (id) => {
    setComparisonResult(null);
    setSelectedDocs((prev) =>
      prev.includes(id)
        ? prev.filter((item) => item !== id)
        : prev.length < 2
          ? [...prev, id]
          : prev
    );
  };

  const toggleAskDocFilter = (id) => {
    setAskDocFilter((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const navGroups = [
    {
      label: "WORKSPACE",
      items: [
        { name: "Overview", icon: Home },
        { name: "Documents", icon: Files },
        { name: "Ask DocuMind", icon: MessageSquareText },
        { name: "Compare", icon: GitCompareArrows },
      ],
    },
    {
      label: "PERSONAL",
      items: [
        { name: "Saved Insights", icon: Bookmark },
        { name: "Activity", icon: Clock3 },
      ],
    },
  ];

  const statusText = !systemStatus.backendOnline
    ? "Backend offline"
    : systemStatus.aiConfigured
      ? `${systemStatus.aiProvider || "AI"} ready · ${systemStatus.chatModel || "model"}`
      : "AI service unavailable";

  const statusTone = !systemStatus.backendOnline
    ? "offline"
    : systemStatus.aiConfigured
      ? "online"
      : "warning";

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon"><BookOpen size={21} /></div>
          <div>
            <h2>DocuMind<span> AI</span></h2>
            <p>YOUR KNOWLEDGE SPACE</p>
          </div>
          <button className="mobile-close" onClick={() => setMobileOpen(false)}>
            <X size={19} />
          </button>
        </div>

        <button className="new-question" onClick={startNewQuestion}>
          <Plus size={17} /> New question
        </button>

        <nav className="navigation">
          {navGroups.map((group) => (
            <div className="nav-group" key={group.label}>
              <p className="nav-label">{group.label}</p>
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.name}
                    className={`nav-item ${activePage === item.name ? "active" : ""}`}
                    onClick={() => navigate(item.name)}
                  >
                    <Icon size={18} strokeWidth={1.8} />
                    <span>{item.name}</span>
                    {item.name === "Saved Insights" && saved.length > 0 && (
                      <span className="nav-count">{saved.length}</span>
                    )}
                    {item.name === "Documents" && documents.length > 0 && (
                      <span className="nav-count">{documents.length}</span>
                    )}
                  </button>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="privacy-note">
            <ShieldCheck size={18} />
            <div>
              <strong>Evidence-first AI</strong>
              <p>Answers are grounded strictly in your indexed documents.</p>
            </div>
          </div>
          <div className="profile">
            <div className="avatar">KH</div>
            <div className="profile-info">
              <strong>{userEmail || "My Workspace"}</strong>
              <span>{systemStatus.vectorBackend || "Local RAG store"}</span>
            </div>
            {onSignOut && (
              <button
                aria-label="Sign out"
                className="sign-out-button"
                onClick={onSignOut}
                title="Sign out"
                type="button"
              >
                <LogOut size={18} />
              </button>
            )}
          </div>
        </div>
      </aside>

      {mobileOpen && (
        <div className="mobile-overlay" onClick={() => setMobileOpen(false)} />
      )}

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="menu-button" onClick={() => setMobileOpen(true)}>
              <Menu size={21} />
            </button>
            <div className="breadcrumb">
              Workspace <ChevronRight size={14} /> <strong>{activePage}</strong>
            </div>
          </div>
          <div className="topbar-right">
            <span className={`status-dot ${statusTone}`}></span>
            <span className="workspace-status">{statusText}</span>
          </div>
        </header>

        <div className="page-content">
          {errorBanner && (
            <div className="alert-banner">
              <AlertTriangle size={17} />
              <span>{errorBanner}</span>
              <button className="icon-button" onClick={() => setErrorBanner("")}>
                <X size={16} />
              </button>
            </div>
          )}

          {systemStatus.backendOnline && !systemStatus.aiConfigured && (
            <div className="alert-banner warning">
              <AlertTriangle size={17} />
              <span>{systemStatus.aiMessage || "Configure the AI service to enable document indexing and RAG queries."}</span>
            </div>
          )}

          {activePage === "Overview" && (
            <Overview
              documents={documents}
              activities={activities}
              stats={overviewStats}
              onNavigate={navigate}
              onUpload={() => fileInput.current?.click()}
            />
          )}

          {activePage === "Documents" && (
            <section>
              <PageHeading
                eyebrow="YOUR KNOWLEDGE BASE"
                title="My Documents"
                description="Upload PDF, DOCX, or TXT files to chunk, embed, and index them for RAG retrieval."
                action={
                  <button
                    className="primary-button"
                    onClick={() => fileInput.current?.click()}
                  >
                    <Plus size={17} /> Add documents
                  </button>
                }
              />

              <div className="document-toolbar">
                <div className="search-box">
                  <Search size={17} />
                  <input
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search your documents..."
                  />
                </div>
                <div className="filter-select">
                  <Filter size={16} />
                  <select value={category} onChange={(e) => setCategory(e.target.value)}>
                    {categories.map((item) => (
                      <option key={item}>{item}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="section-heading">
                <div>
                  <h3>Indexed documents</h3>
                  <p>{filteredDocuments.length} document(s) in your knowledge base</p>
                </div>
                <span className="subtle-label">Vector indexed</span>
              </div>

              <div className="document-list">
                {filteredDocuments.map((doc) => (
                  <DocumentRow key={doc.id} doc={doc} onDelete={deleteDocument} />
                ))}
                {filteredDocuments.length === 0 && (
                  <EmptyState
                    title="No documents found"
                    text="Upload a PDF, DOCX, or TXT document to start asking grounded questions."
                  />
                )}
              </div>
            </section>
          )}

          {activePage === "Ask DocuMind" && (
            <AskPage
              documents={documents}
              askDocFilter={askDocFilter}
              toggleAskDocFilter={toggleAskDocFilter}
              clearDocFilter={() => setAskDocFilter([])}
              query={query}
              setQuery={setQuery}
              answer={answer}
              asking={asking}
              askQuestion={askQuestion}
              saved={saved}
              toggleSave={toggleSave}
              checkedActions={checkedActions}
              setCheckedActions={setCheckedActions}
              expandedSource={expandedSource}
              setExpandedSource={setExpandedSource}
              onNavigate={navigate}
            />
          )}

          {activePage === "Compare" && (
            <ComparePage
              documents={documents}
              selectedDocs={selectedDocs}
              toggleSelected={toggleSelected}
              compareQuestion={compareQuestion}
              setCompareQuestion={setCompareQuestion}
              comparing={comparing}
              runComparison={runComparison}
              comparisonResult={comparisonResult}
              onNavigate={navigate}
            />
          )}

          {activePage === "Saved Insights" && (
            <section>
              <PageHeading
                eyebrow="YOUR PERSONAL LIBRARY"
                title="Saved Insights"
                description="Keep verified answers, citations, and action plans close at hand."
              />
              {saved.length === 0 ? (
                <EmptyState
                  title="Nothing saved yet"
                  text="Answers you save from Ask DocuMind will be stored here."
                />
              ) : (
                saved.map((item) => (
                  <div className="saved-card" key={item.id}>
                    <div className="saved-card-top">
                      <span className="tag">
                        <Bookmark size={13} /> SAVED INSIGHT
                      </span>
                      <button
                        className="icon-button danger"
                        title="Delete insight"
                        onClick={() => removeSavedInsight(item.id)}
                      >
                        <Trash2 size={17} />
                      </button>
                    </div>
                    <h3>{item.question}</h3>
                    <p>{item.answer}</p>

                    {item.actions?.length > 0 && (
                      <div className="saved-meta-list">
                        <strong>Suggested next steps</strong>
                        <ul>
                          {item.actions.map((step, i) => (
                            <li key={i}>{step}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {item.missing_info && (
                      <div className="saved-verify-note">
                        <ShieldCheck size={14} /> <span>{item.missing_info}</span>
                      </div>
                    )}

                    {item.sources?.length > 0 && (
                      <div className="saved-sources-row">
                        {item.sources.slice(0, 3).map((src, idx) => (
                          <span className="source-line" key={idx}>
                            <FileText size={14} /> {src.filename}
                            {src.page_number ? ` · Page ${src.page_number}` : ""}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </section>
          )}

          {activePage === "Activity" && (
            <section>
              <PageHeading
                eyebrow="WORKSPACE HISTORY"
                title="Recent Activity"
                description="Audit trail of document uploads, RAG questions, comparisons, and saved insights."
              />
              <div className="activity-card">
                {activities.length === 0 ? (
                  <EmptyState
                    title="No activity yet"
                    text="Uploads, questions, and comparisons will appear in your workspace timeline."
                  />
                ) : (
                  activities.map((item) => {
                    const Icon = item.icon;
                    return (
                      <div className="activity-row" key={item.id}>
                        <div className="activity-icon"><Icon size={18} /></div>
                        <div className="activity-detail">
                          <strong>{item.title}</strong>
                          <p>{item.detail}</p>
                        </div>
                        <span className="activity-time">{item.time}</span>
                      </div>
                    );
                  })
                )}
              </div>
            </section>
          )}
        </div>
      </main>

      <input
        ref={fileInput}
        type="file"
        accept=".pdf,.docx,.txt"
        multiple
        disabled={uploading}
        hidden
        onChange={(e) => {
          handleFiles(e.target.files);
          e.target.value = "";
        }}
      />

      {showUpload && (
        <div
          className="modal-backdrop"
          onClick={() => !uploading && setShowUpload(false)}
        >
          <div className="upload-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-heading">
              <div>
                <h2>Add documents</h2>
                <p>Files will be parsed, chunked, and embedded into your RAG store.</p>
              </div>
              <button
                className="icon-button"
                disabled={uploading}
                onClick={() => setShowUpload(false)}
              >
                <X size={19} />
              </button>
            </div>

            <div className="upload-category-row">
              <label htmlFor="upload-category">Category</label>
              <select
                id="upload-category"
                value={uploadCategory}
                disabled={uploading}
                onChange={(e) => setUploadCategory(e.target.value)}
              >
                {CATEGORY_OPTIONS.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div
              className="upload-dropzone"
              role="button"
              tabIndex={0}
              aria-disabled={uploading}
              onClick={() => !uploading && fileInput.current?.click()}
              onKeyDown={(event) => {
                if (!uploading && (event.key === "Enter" || event.key === " ")) {
                  event.preventDefault();
                  fileInput.current?.click();
                }
              }}
              onDragOver={(event) => event.preventDefault()}
              onDrop={(event) => {
                event.preventDefault();
                if (!uploading) handleFiles(event.dataTransfer.files);
              }}
            >
              <FileUp size={20} />
              <span><strong>Drop files here</strong> or browse your device</span>
              <small>PDF, DOCX, or TXT</small>
            </div>

            <div className="upload-files">
              {uploadQueue.map((item, index) => (
                <div className="upload-file" key={index}>
                  <div className="file-icon blue"><FileText size={19} /></div>
                  <div className="upload-file-info">
                    <strong>{item.name}</strong>
                    <span>{item.size}</span>
                  </div>
                  <button
                    className="icon-button danger"
                    disabled={uploading}
                    onClick={() =>
                      setUploadQueue((prev) => prev.filter((_, i) => i !== index))
                    }
                  >
                    <X size={17} />
                  </button>
                </div>
              ))}
              {uploadQueue.length === 0 && (
                <p className="muted">No files selected.</p>
              )}
            </div>

            <div className="modal-actions">
              <button
                className="secondary-button"
                disabled={uploading}
                onClick={() => setShowUpload(false)}
              >
                Cancel
              </button>
              <button
                className="primary-button"
                disabled={!uploadQueue.length || uploading}
                onClick={finishUpload}
              >
                {uploading ? (
                  <>
                    <Loader2 size={16} className="spin" /> Indexing...
                  </>
                ) : (
                  "Upload & index"
                )}
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}

function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="page-description">{description}</p>
      </div>
      {action}
    </div>
  );
}

function Overview({ documents, activities, stats, onNavigate, onUpload }) {
  return (
    <section>
      <PageHeading
        eyebrow="YOUR PERSONAL KNOWLEDGE SPACE"
        title="Good to see you."
        description="Your documents, indexed and ready for evidence-backed intelligence."
      />

      <div className="welcome-panel">
        <div className="welcome-copy">
          <span className="welcome-label">
            <Sparkles size={14} /> RESPONSIBLE RAG ASSISTANT
          </span>
          <h2>
            Make sense of your documents.<br />Make better-informed decisions.
          </h2>
          <p>
            Ask questions in natural language, compare policies side-by-side,
            and turn verified passages into clear next steps.
          </p>
          <button
            className="welcome-button"
            onClick={() => onNavigate("Ask DocuMind")}
          >
            Ask your documents <ArrowUpRight size={17} />
          </button>
        </div>
        <div className="welcome-art">
          <div className="art-circle circle-one"></div>
          <div className="art-circle circle-two"></div>
          <div className="art-document">
            <FileText size={37} />
            <span>YOUR DOCUMENTS</span>
            <div></div>
            <div></div>
            <div></div>
          </div>
          <div className="art-spark"><Sparkles size={24} /></div>
        </div>
      </div>

      <div className="stats-grid">
        <StatCard
          icon={Files}
          label="Total documents"
          value={stats.total_documents}
          note="Indexed in your library"
        />
        <StatCard
          icon={MessageSquareText}
          label="Questions asked"
          value={stats.questions_asked}
          note="RAG queries run"
        />
        <StatCard
          icon={Bookmark}
          label="Saved insights"
          value={stats.saved_insights}
          note="Verified findings saved"
        />
      </div>

      <div className="overview-grid">
        <div className="content-card">
          <div className="card-heading">
            <div>
              <h3>Recent documents</h3>
              <p>Your latest indexed files</p>
            </div>
            <button
              className="text-button"
              onClick={() => onNavigate("Documents")}
            >
              View all <ChevronRight size={15} />
            </button>
          </div>
          {documents.slice(0, 3).map((doc) => (
            <DocumentRow key={doc.id} doc={doc} compact />
          ))}
          {documents.length === 0 && (
            <p className="muted">Your library is empty. Upload a file to begin.</p>
          )}
        </div>

        <div className="content-card">
          <div className="card-heading">
            <div>
              <h3>Recent activity</h3>
              <p>Your latest workspace updates</p>
            </div>
            <button
              className="icon-button"
              onClick={() => onNavigate("Activity")}
            >
              <ArrowUpRight size={17} />
            </button>
          </div>
          {activities.slice(0, 3).map((item) => {
            const Icon = item.icon;
            return (
              <div className="mini-activity" key={item.id}>
                <div className="mini-activity-icon"><Icon size={17} /></div>
                <div>
                  <strong>{item.title}</strong>
                  <span>{item.time}</span>
                </div>
              </div>
            );
          })}
          {activities.length === 0 && (
            <p className="muted">No recent activity yet.</p>
          )}
        </div>
      </div>

      <div className="quick-start">
        <div>
          <span className="quick-icon"><FileUp size={19} /></span>
          <div>
            <strong>Build your knowledge base</strong>
            <p>Upload PDF, DOCX, or TXT files to power semantic retrieval and Q&A.</p>
          </div>
        </div>
        <button className="secondary-button" onClick={onUpload}>
          Upload documents <Plus size={16} />
        </button>
      </div>
    </section>
  );
}

function StatCard({ icon: Icon, label, value, note }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <Icon size={19} />
      </div>
      <h2>{value}</h2>
      <p>{note}</p>
    </div>
  );
}

function DocumentRow({ doc, onDelete, compact = false }) {
  return (
    <div className={`document-row ${compact ? "compact" : ""}`}>
      <div className={`file-icon ${doc.color}`}><FileText size={20} /></div>
      <div className="document-info">
        <strong>{doc.name}</strong>
        <span>
          {doc.type} · {doc.size}
          {doc.chunkCount ? ` · ${doc.chunkCount} chunks` : ""}
          {doc.date ? ` · ${doc.date}` : ""}
        </span>
      </div>
      <span className="category-tag">{doc.category}</span>
      {onDelete && (
        <button
          className="icon-button danger"
          title="Remove document"
          onClick={() => onDelete(doc.id)}
        >
          <Trash2 size={16} />
        </button>
      )}
    </div>
  );
}

function AskPage({
  documents,
  askDocFilter,
  toggleAskDocFilter,
  clearDocFilter,
  query,
  setQuery,
  answer,
  asking,
  askQuestion,
  saved,
  toggleSave,
  checkedActions,
  setCheckedActions,
  expandedSource,
  setExpandedSource,
  onNavigate,
}) {
  const examples = [
    "What are the main eligibility rules, deadlines, and approval steps?",
    "Summarise the key obligations, penalties, or conditions I need to follow.",
    "What critical details or exceptions are mentioned in these documents?",
  ];

  const isSaved =
    answer &&
    saved.some(
      (item) => item.question === answer.question && item.answer === answer.answer
    );

  const evidenceLabel =
    answer?.evidence_status === "sufficient"
      ? "GROUNDED IN DOCUMENTS"
      : answer?.evidence_status === "insufficient"
        ? "INSUFFICIENT EVIDENCE"
        : "PARTIAL EVIDENCE · VERIFY";

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      askQuestion();
    }
  };

  return (
    <section>
      <PageHeading
        eyebrow="DOCUMENT INTELLIGENCE"
        title="Ask DocuMind"
        description="Ask a question in plain English. Get a local Ollama RAG answer traced back to exact source passages."
      />

      <div className="ask-layout">
        <div className="ask-main">
          <div className="question-panel">
            <div className="question-label">
              <Sparkles size={17} /> What would you like to understand?
            </div>
            <textarea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              maxLength={4000}
              placeholder="For example: What documents or approvals are required before starting?"
              rows={4}
            />
            <div className="question-count">{query.length}/4000 characters</div>

            {documents.length > 0 && (
              <div className="scope-bar">
                <span className="scope-label">Scope:</span>
                <button
                  type="button"
                  className={`scope-chip ${askDocFilter.length === 0 ? "active" : ""}`}
                  onClick={clearDocFilter}
                >
                  All documents ({documents.length})
                </button>
                {documents.map((doc) => (
                  <button
                    type="button"
                    key={doc.id}
                    className={`scope-chip ${askDocFilter.includes(doc.id) ? "active" : ""}`}
                    onClick={() => toggleAskDocFilter(doc.id)}
                  >
                    {doc.name}
                  </button>
                ))}
              </div>
            )}

            <div className="question-footer">
              <span>
                {documents.length === 0
                  ? "Upload a document first to query your library"
                  : "Press Enter to submit · Shift+Enter for new line"}
              </span>
              <button
                className="primary-button"
                onClick={askQuestion}
                disabled={!query.trim() || asking}
              >
                {asking ? (
                  <>
                    <Loader2 size={16} className="spin" /> Thinking...
                  </>
                ) : (
                  <>
                    Ask question <Send size={16} />
                  </>
                )}
              </button>
            </div>
          </div>

          {!answer && !asking && (
            <div className="examples-panel">
              <h3>Not sure where to start?</h3>
              <p>Try one of these decision-support prompts.</p>
              {examples.map((item, index) => (
                <button
                  className="example-question"
                  key={index}
                  onClick={() => setQuery(item)}
                >
                  <MessageSquareText size={16} />
                  <span>{item}</span>
                  <ArrowUpRight size={15} />
                </button>
              ))}
            </div>
          )}

          {asking && (
            <div className="answer-panel loading-panel">
              <Loader2 size={22} className="spin" />
              <div>
                <strong>Retrieving relevant passages...</strong>
                <p>Searching vector embeddings and synthesizing a cited response.</p>
              </div>
            </div>
          )}

          {answer && !asking && (
            <div className="answer-panel">
              <div className="answer-heading">
                <div>
                  <span className={`answer-status ${answer.evidence_status || "sufficient"}`}>
                    <CheckCircle2 size={14} /> {evidenceLabel}
                  </span>
                  <h3>Your answer</h3>
                </div>
                <button
                  className={`save-button ${isSaved ? "saved" : ""}`}
                  onClick={toggleSave}
                >
                  <Bookmark size={16} /> {isSaved ? "Saved" : "Save insight"}
                </button>
              </div>

              <div className="asked-question">
                <span>YOUR QUESTION</span>
                <p>{answer.question}</p>
              </div>

              <div className="answer-text">{answer.answer}</div>

              {answer.key_insights?.length > 0 && (
                <div className="insights-block">
                  <h4>Key extracted insights</h4>
                  <ul>
                    {answer.key_insights.map((insight, idx) => (
                      <li key={idx}>{insight}</li>
                    ))}
                  </ul>
                </div>
              )}

              {answer.sources?.length > 0 && (
                <div className="evidence-block">
                  <div className="evidence-title">
                    <ShieldCheck size={18} />
                    <strong>Supporting sources ({answer.sources.length})</strong>
                  </div>
                  <div className="source-list">
                    {answer.sources.map((src, idx) => (
                      <div className="source-item" key={idx}>
                        <button
                          type="button"
                          className="source-chip"
                          onClick={() =>
                            setExpandedSource(expandedSource === idx ? -1 : idx)
                          }
                        >
                          <FileText size={17} />
                          <span>{src.filename}</span>
                          <b>
                            {src.page_number ? `Page ${src.page_number}` : "Document"}
                            {src.relevance !== undefined ? ` · ${src.relevance}% match` : ""}
                          </b>
                        </button>
                        {expandedSource === idx && src.excerpt && (
                          <p className="source-excerpt">“{src.excerpt}”</p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {answer.actions?.length > 0 && (
                <div className="action-block">
                  <h4>Suggested next steps</h4>
                  <p>Use this checklist to turn findings into verified action.</p>
                  {answer.actions.map((item, index) => (
                    <label className="check-row" key={index}>
                      <input
                        type="checkbox"
                        checked={checkedActions.includes(index)}
                        onChange={() =>
                          setCheckedActions((prev) =>
                            prev.includes(index)
                              ? prev.filter((x) => x !== index)
                              : [...prev, index]
                          )
                        }
                      />
                      <span>{item}</span>
                    </label>
                  ))}
                </div>
              )}

              {answer.missing_info && (
                <div className="missing-block">
                  <strong>
                    <ShieldCheck size={17} /> Information to verify
                  </strong>
                  <p>{answer.missing_info}</p>
                </div>
              )}

              <div className="human-note">
                <span><CheckCircle2 size={17} /></span>
                <p>
                  <strong>You remain in control.</strong>{" "}
                  {answer.review_note ||
                    "Verify the cited passages and confirm important requirements with the relevant authority before acting."}
                </p>
              </div>
            </div>
          )}
        </div>

        <aside className="ask-side">
          <div className="side-info-card">
            <div className="side-info-icon"><FolderOpen size={20} /></div>
            <h3>Your documents matter</h3>
            <p>
              DocuMind retrieves the most semantically relevant chunks from your
              uploaded library instead of guessing from general knowledge.
            </p>
            <button
              className="text-button"
              onClick={() => onNavigate("Documents")}
            >
              View document library <ArrowUpRight size={15} />
            </button>
          </div>
          <div className="side-info-card quiet-card">
            <ShieldCheck size={21} />
            <h3>Responsible RAG</h3>
            <p>
              Every response surfaces page-level citations, action checklists,
              and explicit gaps so you can verify before deciding.
            </p>
          </div>
        </aside>
      </div>
    </section>
  );
}

function ComparePage({
  documents,
  selectedDocs,
  toggleSelected,
  compareQuestion,
  setCompareQuestion,
  comparing,
  runComparison,
  comparisonResult,
  onNavigate,
}) {
  const chosen = documents.filter((doc) => selectedDocs.includes(doc.id));
  const comp = comparisonResult?.comparison;

  return (
    <section>
      <PageHeading
        eyebrow="DOCUMENT ANALYSIS"
        title="Compare documents"
        description="Select two indexed documents to analyze similarities, differences, gaps, and verification steps."
      />

      <div className="compare-instructions">
        <GitCompareArrows size={20} />
        <div>
          <strong>Select two documents</strong>
          <p>
            Pick any two documents below and enter what you want to compare.
          </p>
        </div>
        <span>{chosen.length}/2 selected</span>
      </div>

      {documents.length < 2 ? (
        <EmptyState
          title="Upload at least two documents"
          text="Go to My Documents and add two PDF, DOCX, or TXT files to compare them."
          action={
            <button
              className="primary-button"
              onClick={() => onNavigate("Documents")}
            >
              Go to Documents
            </button>
          }
        />
      ) : (
        <div className="compare-document-grid">
          {documents.map((doc) => (
            <button
              key={doc.id}
              className={`compare-document ${selectedDocs.includes(doc.id) ? "selected" : ""}`}
              onClick={() => toggleSelected(doc.id)}
              disabled={!selectedDocs.includes(doc.id) && selectedDocs.length === 2}
            >
              <div className={`file-icon ${doc.color}`}><FileText size={22} /></div>
              <strong>{doc.name}</strong>
              <span>{doc.type} · {doc.size}</span>
              <div className="select-indicator">
                {selectedDocs.includes(doc.id) ? <Check size={15} /> : <Plus size={15} />}
              </div>
            </button>
          ))}
        </div>
      )}

      {chosen.length === 2 ? (
        <div className="comparison-preview">
          <div className="card-heading">
            <div>
              <h3>Comparison workspace</h3>
              <p>Selected documents are ready for local Ollama comparison analysis.</p>
            </div>
            <span className="tag">2 SELECTED</span>
          </div>

          <div className="comparison-columns">
            {chosen.map((doc, idx) => (
              <div key={doc.id}>
                <span className="doc-slot-label">DOCUMENT {idx === 0 ? "A" : "B"}</span>
                <strong>{doc.name}</strong>
                <span>{doc.category} · {doc.size}</span>
              </div>
            ))}
          </div>

          <div className="compare-prompt-box">
            <label htmlFor="compare-question">Comparison focus</label>
            <div className="compare-input-row">
              <input
                id="compare-question"
                value={compareQuestion}
                onChange={(e) => setCompareQuestion(e.target.value)}
                placeholder="What should DocuMind compare between these two documents?"
              />
              <button
                className="primary-button"
                disabled={comparing}
                onClick={runComparison}
              >
                {comparing ? (
                  <>
                    <Loader2 size={16} className="spin" /> Comparing...
                  </>
                ) : (
                  <>
                    Run comparison <GitCompareArrows size={16} />
                  </>
                )}
              </button>
            </div>
          </div>

          {comp && (
            <div className="comparison-results">
              <div className="compare-summary-box">
                <h4>Executive summary</h4>
                <p>{comp.summary}</p>
              </div>

              {comp.differences?.length > 0 && (
                <div className="compare-section">
                  <h4>Key differences</h4>
                  <div className="diff-list">
                    {comp.differences.map((diff, idx) => (
                      <div className="diff-card" key={idx}>
                        <strong className="diff-topic">{diff.topic}</strong>
                        <div className="diff-cols">
                          <div>
                            <span>{comparisonResult.document_a.filename}</span>
                            <p>{diff.doc_a_detail}</p>
                          </div>
                          <div>
                            <span>{comparisonResult.document_b.filename}</span>
                            <p>{diff.doc_b_detail}</p>
                          </div>
                        </div>
                        {diff.implication && (
                          <p className="diff-implication">
                            <strong>Implication:</strong> {diff.implication}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {comp.similarities?.length > 0 && (
                <div className="compare-section">
                  <h4>Similarities</h4>
                  <ul className="compare-list">
                    {comp.similarities.map((sim, idx) => (
                      <li key={idx}>
                        <strong>{sim.topic}:</strong> {sim.detail}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {comp.missing_details?.length > 0 && (
                <div className="missing-block">
                  <strong><ShieldCheck size={17} /> Gaps & missing details</strong>
                  <ul className="compare-list compact">
                    {comp.missing_details.map((gap, idx) => (
                      <li key={idx}>{gap}</li>
                    ))}
                  </ul>
                </div>
              )}

              {comp.recommendations?.length > 0 && (
                <div className="human-note">
                  <span><CheckCircle2 size={17} /></span>
                  <div>
                    <strong>Recommended verification steps</strong>
                    <ul className="compare-list compact">
                      {comp.recommendations.map((rec, idx) => (
                        <li key={idx}>{rec}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      ) : (
        documents.length >= 2 && (
          <EmptyState
            title="Your comparison will appear here"
            text="Select two documents above to run a structured comparison."
          />
        )
      )}
    </section>
  );
}

function EmptyState({ title, text, action = null }) {
  return (
    <div className="empty-state">
      <div><Files size={24} /></div>
      <h3>{title}</h3>
      <p>{text}</p>
      {action && <div className="empty-action">{action}</div>}
    </div>
  );
}

export default App;
