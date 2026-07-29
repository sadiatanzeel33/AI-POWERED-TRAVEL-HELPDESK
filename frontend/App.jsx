import React, { useState, useEffect } from 'react';
import './App.css';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export default function App() {
  const [flights, setFlights] = useState([]);
  const [selectedFlight, setSelectedFlight] = useState(null);
  const [expenses, setExpenses] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState('flights'); // flights, expenses, analytics, alerts

  useEffect(() => {
    fetchFlights();
    fetchNotifications();
    const interval = setInterval(fetchFlights, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (selectedFlight) {
      fetchFlightExpenses(selectedFlight.flight_id);
    }
  }, [selectedFlight]);

  // ========== API Calls ==========
  const fetchFlights = async () => {
    try {
      const res = await fetch(`${API_BASE}/flights`);
      const data = await res.json();
      setFlights(data.flights || []);
    } catch (e) {
      console.error('Fetch flights error:', e);
    }
  };

  const fetchFlightExpenses = async (flightId) => {
    try {
      const res = await fetch(`${API_BASE}/expenses/flight/${flightId}`);
      const data = await res.json();
      setExpenses(data.expenses || []);
    } catch (e) {
      console.error('Fetch expenses error:', e);
    }
  };

  const fetchNotifications = async () => {
    try {
      const res = await fetch(`${API_BASE}/notifications?limit=20`);
      const data = await res.json();
      setNotifications(data.notifications || []);
    } catch (e) {
      console.error('Fetch notifications error:', e);
    }
  };

  const addFlight = async (e) => {
    e.preventDefault();
    const formData = new FormData(e.target);
    
    const flightData = {
      booking_ref: formData.get('booking_ref'),
      airline: formData.get('airline'),
      flight_number: formData.get('flight_number'),
      origin: formData.get('origin'),
      destination: formData.get('destination'),
      departure: new Date(formData.get('departure')).toISOString(),
      arrival: new Date(formData.get('arrival')).toISOString(),
      passenger_name: formData.get('passenger_name'),
      cost_pkr: parseFloat(formData.get('cost_pkr') || 0),
      cost_usd: parseFloat(formData.get('cost_usd') || 0),
    };

    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/flights/add`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(flightData),
      });
      
      if (res.ok) {
        alert('✅ Flight added successfully');
        e.target.reset();
        fetchFlights();
      } else {
        alert('❌ Failed to add flight');
      }
    } catch (e) {
      alert('Error: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  const addExpense = async (e) => {
    e.preventDefault();
    if (!selectedFlight) {
      alert('Select a flight first');
      return;
    }

    const formData = new FormData(e.target);
    const expenseData = {
      flight_id: selectedFlight.flight_id,
      category: formData.get('category'),
      amount_pkr: parseFloat(formData.get('amount_pkr') || 0),
      amount_usd: parseFloat(formData.get('amount_usd') || 0),
      date: new Date(formData.get('date')).toISOString(),
      description: formData.get('description'),
      expense_id: `EXP_${Date.now()}`,
    };

    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/expenses/add`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(expenseData),
      });

      if (res.ok) {
        alert('✅ Expense recorded');
        e.target.reset();
        fetchFlightExpenses(selectedFlight.flight_id);
      }
    } catch (e) {
      alert('Error: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  const trackFlightStatus = async (flightId) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/flights/${flightId}/track`);
      const data = await res.json();
      alert(`Status: ${data.status_data?.status || 'N/A'}\nAnalysis: ${data.analysis || 'N/A'}`);
    } catch (e) {
      alert('Error tracking flight: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  const optimizeExpenses = async (flightId) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/expenses/${flightId}/optimize`, {
        method: 'POST',
      });
      const data = await res.json();
      alert('Optimization Recommendations:\n' + JSON.stringify(data, null, 2));
    } catch (e) {
      alert('Error: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  // ========== UI Components ==========

  const FlightsList = () => (
    <div className="tab-content">
      <h2>✈️ Tracked Flights</h2>
      <form onSubmit={addFlight} className="form">
        <h3>Add New Flight</h3>
        <div className="form-grid">
          <input name="booking_ref" placeholder="Booking Reference" required />
          <input name="airline" placeholder="Airline (e.g., PK)" required />
          <input name="flight_number" placeholder="Flight Number" required />
          <input name="origin" placeholder="Origin (IATA)" required />
          <input name="destination" placeholder="Destination (IATA)" required />
          <input name="passenger_name" placeholder="Passenger Name" required />
          <input name="departure" type="datetime-local" required />
          <input name="arrival" type="datetime-local" required />
          <input name="cost_pkr" type="number" placeholder="Cost (PKR)" />
          <input name="cost_usd" type="number" placeholder="Cost (USD)" />
        </div>
        <button type="submit" disabled={loading}>
          {loading ? 'Adding...' : 'Add Flight'}
        </button>
      </form>

      <div className="flights-list">
        {flights.map((flight) => (
          <div
            key={flight.flight_id}
            className={`flight-card ${selectedFlight?.flight_id === flight.flight_id ? 'selected' : ''}`}
            onClick={() => setSelectedFlight(flight)}
          >
            <div className="flight-header">
              <h3>{flight.airline} {flight.flight_number}</h3>
              <span className={`status ${flight.status}`}>{flight.status.toUpperCase()}</span>
            </div>
            <div className="flight-route">
              <span className="airport">{flight.origin}</span>
              <span className="arrow">→</span>
              <span className="airport">{flight.destination}</span>
            </div>
            <div className="flight-details">
              <p><strong>Passenger:</strong> {flight.passenger_name}</p>
              <p><strong>Booking:</strong> {flight.booking_ref}</p>
              <p><strong>Departure:</strong> {new Date(flight.departure).toLocaleString()}</p>
              <p><strong>Cost:</strong> PKR {flight.cost_pkr.toLocaleString()} / USD {flight.cost_usd}</p>
            </div>
            <div className="flight-actions">
              <button onClick={(e) => { e.stopPropagation(); trackFlightStatus(flight.flight_id); }}>
                📍 Track Status
              </button>
              <button onClick={(e) => { e.stopPropagation(); optimizeExpenses(flight.flight_id); }}>
                💰 Optimize Cost
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );

  const ExpensesTab = () => (
    <div className="tab-content">
      <h2>💸 Travel Expenses</h2>
      {selectedFlight ? (
        <>
          <div className="selected-flight-info">
            <h3>{selectedFlight.airline} {selectedFlight.flight_number} - {selectedFlight.booking_ref}</h3>
          </div>

          <form onSubmit={addExpense} className="form">
            <h3>Add Expense</h3>
            <div className="form-grid">
              <select name="category" required>
                <option value="">Select Category</option>
                <option value="flight">Flight</option>
                <option value="hotel">Hotel</option>
                <option value="transport">Transport</option>
                <option value="meals">Meals</option>
                <option value="misc">Miscellaneous</option>
              </select>
              <input name="amount_pkr" type="number" placeholder="Amount (PKR)" />
              <input name="amount_usd" type="number" placeholder="Amount (USD)" />
              <input name="date" type="date" required />
              <textarea name="description" placeholder="Description" style={{ gridColumn: '1/-1' }} />
            </div>
            <button type="submit" disabled={loading}>
              {loading ? 'Adding...' : 'Record Expense'}
            </button>
          </form>

          <div className="expenses-list">
            <h3>Expense Breakdown</h3>
            {expenses.length > 0 ? (
              <>
                <table>
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Category</th>
                      <th>Description</th>
                      <th>PKR</th>
                      <th>USD</th>
                    </tr>
                  </thead>
                  <tbody>
                    {expenses.map((exp) => (
                      <tr key={exp.expense_id}>
                        <td>{new Date(exp.date).toLocaleDateString()}</td>
                        <td>{exp.category}</td>
                        <td>{exp.description}</td>
                        <td>PKR {exp.amount_pkr.toLocaleString()}</td>
                        <td>USD {exp.amount_usd}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <div className="expense-summary">
                  <p><strong>Total:</strong> PKR {expenses.reduce((sum, e) => sum + e.amount_pkr, 0).toLocaleString()} / USD {expenses.reduce((sum, e) => sum + e.amount_usd, 0)}</p>
                </div>
              </>
            ) : (
              <p>No expenses recorded for this flight</p>
            )}
          </div>
        </>
      ) : (
        <p className="warning">Select a flight to view expenses</p>
      )}
    </div>
  );

  const AlertsTab = () => (
    <div className="tab-content">
      <h2>🔔 Notifications Log</h2>
      <div className="notifications-list">
        {notifications.length > 0 ? (
          notifications.map((notif, i) => (
            <div key={i} className={`notification ${notif.status}`}>
              <div className="notif-header">
                <span className="channel">{notif.channel.toUpperCase()}</span>
                <span className="status">{notif.status}</span>
                <span className="time">{new Date(notif.timestamp).toLocaleString()}</span>
              </div>
              <p>{notif.message}</p>
            </div>
          ))
        ) : (
          <p>No notifications yet</p>
        )}
      </div>
    </div>
  );

  // ========== Main Render ==========

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <h1>✈️ TCF Travel AI System</h1>
          <p>Intelligent Flight & Expense Management</p>
        </div>
        <div className="connection-status">
          <span className="dot"></span> Connected
        </div>
      </header>

      <nav className="tabs">
        <button
          className={`tab-btn ${tab === 'flights' ? 'active' : ''}`}
          onClick={() => setTab('flights')}
        >
          ✈️ Flights ({flights.length})
        </button>
        <button
          className={`tab-btn ${tab === 'expenses' ? 'active' : ''}`}
          onClick={() => setTab('expenses')}
        >
          💸 Expenses
        </button>
        <button
          className={`tab-btn ${tab === 'alerts' ? 'active' : ''}`}
          onClick={() => setTab('alerts')}
        >
          🔔 Alerts ({notifications.length})
        </button>
      </nav>

      <main className="main">
        {tab === 'flights' && <FlightsList />}
        {tab === 'expenses' && <ExpensesTab />}
        {tab === 'alerts' && <AlertsTab />}
      </main>

      <footer className="footer">
        <p>TCF Travel AI System © 2024 | Local Agent • Cloud Backend • AI Optimization</p>
      </footer>
    </div>
  );
}
