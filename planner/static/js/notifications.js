/**
 * StudyPlanner Notification System
 * Handles browser notifications for scheduled study sessions
 * 
 * Features:
 * - Browser Notification API
 * - Time-based triggers using setTimeout/setInterval
 * - Works across page refreshes
 * - Automatic permission request
 */

class NotificationManager {
  constructor() {
    this.sessions = [];
    this.scheduledTimers = {};
    this.planId = null;
    this.init();
  }

  /**
   * Initialize notification system
   * Called when page loads on detail view
   */
  init() {
    // Get plan ID from page element or URL
    const planElement = document.querySelector('[data-plan-id]');
    if (planElement) {
      this.planId = planElement.dataset.planId;
    } else {
      const match = window.location.pathname.match(/\/plan\/(\d+)\//);
      if (match) {
        this.planId = match[1];
      }
    }

    if (!this.planId) {
      console.log('No plan ID found, notifications disabled');
      return;
    }

    // Request notification permission
    this.requestPermission();

    // Load sessions from server
    this.loadSessions();

    // Check and schedule notifications
    this.scheduleNotifications();

    // Periodic check (every minute)
    setInterval(() => this.checkAndNotify(), 60000);
  }

  /**
   * Request browser notification permission
   */
  requestPermission() {
    if ('Notification' in window) {
      if (Notification.permission === 'default') {
        Notification.requestPermission();
      }
    }
  }

  /**
   * Fetch all sessions for this plan from server
   */
  loadSessions() {
    if (!this.planId) return;

    fetch(`/api/sessions/${this.planId}/`)
      .then(response => response.json())
      .then(data => {
        this.sessions = data;
        console.log(`Loaded ${data.length} sessions`);
      })
      .catch(error => console.error('Error loading sessions:', error));
  }

  /**
   * Schedule notifications for all sessions
   */
  scheduleNotifications() {
    this.sessions.forEach(session => {
      this.scheduleSessionNotification(session);
    });
  }

  /**
   * Schedule a single session notification
   * @param {Object} session - Session object from server
   */
  scheduleSessionNotification(session) {
    const sessionStart = new Date(session.session_start);
    const now = new Date();
    const timeUntilStart = sessionStart - now;

    if (timeUntilStart <= 0) {
      // Session already started
      return;
    }

    // Schedule notification to show at session start
    const timerId = setTimeout(() => {
      this.showSessionNotification(session);
    }, timeUntilStart);

    this.scheduledTimers[session.id] = timerId;

    console.log(
      `Scheduled notification for ${session.subject_name || 'Break'} at ${sessionStart.toLocaleString()}`
    );
  }

  /**
   * Show browser notification for a session
   * @param {Object} session - Session object
   */
  showSessionNotification(session) {
    if (!('Notification' in window) || Notification.permission !== 'granted') {
      return;
    }

    const sessionStart = new Date(session.session_start);
    const dayNum = session.day_number;

    let title, options;

    if (session.session_type === 'break') {
      title = 'Break Time!';
      options = {
        body: `5-minute break\n${sessionStart.toLocaleTimeString()}`,
        icon: '⏳',
        tag: `break-${session.id}`,
        requireInteraction: false,
      };
    } else {
      title = `Study: ${session.subject_name}`;
      options = {
        body: `Day ${dayNum} • ${session.duration_minutes} minutes\n${sessionStart.toLocaleTimeString()}`,
        icon: '📚',
        tag: `study-${session.id}`,
        requireInteraction: true,
      };
    }

    const notification = new Notification(title, options);

    // Handle notification click
    notification.onclick = () => {
      window.focus();
      notification.close();
    };
  }

  /**
   * Check and notify (called periodically)
   * This ensures notifications work even if tab loses focus
   */
  checkAndNotify() {
    const now = new Date();
    this.sessions.forEach(session => {
      const sessionStart = new Date(session.session_start);
      const timeDiff = Math.abs(sessionStart - now);

      // If within 2 minutes of start and not yet notified
      if (timeDiff < 120000 && !session.notified) {
        // Make sure it's not already scheduled
        if (!this.scheduledTimers[session.id]) {
          const timeUntilStart = sessionStart - now;
          if (timeUntilStart > 0) {
            const timerId = setTimeout(() => {
              this.showSessionNotification(session);
            }, timeUntilStart);
            this.scheduledTimers[session.id] = timerId;
          }
        }
      }
    });
  }

  /**
   * Clear all scheduled notifications
   */
  clearAll() {
    Object.values(this.scheduledTimers).forEach(timerId => {
      clearTimeout(timerId);
    });
    this.scheduledTimers = {};
  }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
  window.notificationManager = new NotificationManager();
});
