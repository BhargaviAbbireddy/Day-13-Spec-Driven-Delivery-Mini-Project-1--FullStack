import { useCallback, useEffect, useState } from "react";
import { apiClient, ApiError } from "./api/client";
import { CreateTicketForm } from "./components/CreateTicketForm";
import { LoginForm } from "./components/LoginForm";
import { SlaDashboard } from "./components/SlaDashboard";
import { TicketDetail } from "./components/TicketDetail";
import { TicketFilters } from "./components/TicketFilters";
import { TicketList } from "./components/TicketList";
import type {
  SlaSummary,
  Ticket,
  TicketFilterState,
  TokenResponse,
  User,
} from "./types/ticket";

const STORAGE_KEY = "supportpulse_auth_v1";

export function App() {
  const [token, setToken] = useState<string | null>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return saved ? (JSON.parse(saved) as TokenResponse).access_token : null;
    } catch {
      return null;
    }
  });
  const [user, setUser] = useState<User | null>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return saved ? (JSON.parse(saved) as TokenResponse).user : null;
    } catch {
      return null;
    }
  });

  const [summary, setSummary] = useState<SlaSummary | null>(null);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [selectedTicket, setSelectedTicket] = useState<Ticket | null>(null);
  const [filters, setFilters] = useState<TicketFilterState>({
    status: "",
    priority: "",
    overdueOnly: false,
  });

  const [loadingList, setLoadingList] = useState(false);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    if (!token) return;
    setLoadingList(true);
    setError(null);
    try {
      const [summaryResp, listResp] = await Promise.all([
        apiClient.getSlaSummary(token),
        apiClient.listTickets(token, {
          status: filters.status || undefined,
          priority: filters.priority || undefined,
          overdue: filters.overdueOnly ? true : undefined,
        }),
      ]);
      setSummary(summaryResp);
      setTickets(listResp.items);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        localStorage.removeItem(STORAGE_KEY);
        setToken(null);
        setUser(null);
        return;
      }
      setError(err instanceof ApiError ? err.message : "Failed to load tickets.");
    } finally {
      setLoadingList(false);
    }
  }, [token, filters]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  function handleAuthenticated(auth: TokenResponse) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(auth));
    setToken(auth.access_token);
    setUser(auth.user);
    setSelectedTicket(null);
    setFilters({ status: "", priority: "", overdueOnly: false });
  }

  function handleLogout() {
    localStorage.removeItem(STORAGE_KEY);
    setToken(null);
    setUser(null);
    setSummary(null);
    setTickets([]);
    setSelectedTicket(null);
    setFilters({ status: "", priority: "", overdueOnly: false });
  }

  async function handleSelectTicket(ticketId: number) {
    if (!token) return;
    setLoadingDetail(true);
    try {
      const detail = await apiClient.getTicket(token, ticketId);
      setSelectedTicket(detail);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load ticket.");
    } finally {
      setLoadingDetail(false);
    }
  }

  function handleTicketCreated(ticket: Ticket) {
    setSelectedTicket(ticket);
    void loadWorkspace();
  }

  function handleTicketUpdated(ticket: Ticket) {
    setSelectedTicket(ticket);
    void loadWorkspace();
  }

  if (!token || !user) {
    return <LoginForm onAuthenticated={handleAuthenticated} />;
  }

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="top-bar-inner">
          <div className="brand-group">
            <h1>SupportPulse SLA</h1>
            <span className="env-badge">Mini-Project 1</span>
          </div>
          <div className="user-bar">
            <span className="user-pill">
              {user.full_name} <strong>({user.role.toUpperCase()})</strong>
            </span>
            <button type="button" className="btn btn-ghost-light btn-sm" onClick={handleLogout}>
              Sign Out
            </button>
          </div>
        </div>
      </header>

      <main className="main-container">
        <SlaDashboard
          summary={summary}
          loading={loadingList}
          userRole={user.role}
          overdueOnly={filters.overdueOnly}
          onToggleOverdueFilter={() =>
            setFilters((prev) => ({ ...prev, overdueOnly: !prev.overdueOnly }))
          }
        />

        <div className="workspace-grid">
          <div className="primary-col">
            <TicketFilters
              filters={filters}
              onChange={setFilters}
              totalCount={tickets.length}
            />
            <TicketList
              tickets={tickets}
              selectedTicketId={selectedTicket?.id ?? null}
              loading={loadingList}
              error={error}
              onSelectTicket={handleSelectTicket}
            />
          </div>

          <aside className="side-col" aria-label="Create and inspect tickets">
            <TicketDetail
              ticket={selectedTicket}
              loading={loadingDetail}
              token={token}
              userRole={user.role}
              onUpdated={handleTicketUpdated}
              onClose={() => setSelectedTicket(null)}
            />
            <CreateTicketForm token={token} onCreated={handleTicketCreated} />
          </aside>
        </div>
      </main>
    </div>
  );
}

export default App;
