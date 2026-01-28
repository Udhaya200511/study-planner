/**
 * Global Study Reminders System
 * =============================
 * Runs on every page and shows browser notifications for upcoming study sessions.
 * 
 * Features:
 * - Checks for upcoming reminders every 1 minute
 * - Shows browser notification popup automatically
 * - Works even when user is on different pages
 * - Asks for permission on first use
 * - No external dependencies - uses native browser API
 * 
 * Usage: Include this in base.html for all authenticated users
 */

class GlobalReminders {
    constructor() {
        this.reminders = [];
        this.notifiedSessions = new Set(); // Track which sessions we've notified about
        this.loadFromStorage(); // Load from localStorage
        this.init();
    }

    /**
     * Initialize the reminder system
     */
    init() {
        console.log('🔔 Global Reminders System initialized');

        // Ask for notification permission if not already granted
        this.requestPermission();

        // Load reminders immediately on page load
        this.loadReminders();

        // Check for reminders every 1 minute
        setInterval(() => this.checkReminders(), 60 * 1000);

        // Also check every 10 seconds for better responsiveness
        setInterval(() => this.checkReminders(), 10 * 1000);
    }

    /**
     * Request browser notification permission
     */
    requestPermission() {
        if ('Notification' in window) {
            if (Notification.permission === 'default') {
                Notification.requestPermission().then(permission => {
                    if (permission === 'granted') {
                        console.log('✅ Notification permission granted');
                    }
                });
            } else if (Notification.permission === 'granted') {
                console.log('✅ Notification permission already granted');
            } else {
                console.log('⚠️ Notification permission denied');
            }
        } else {
            console.log('⚠️ Browser does not support notifications');
        }
    }

    /**
     * Fetch upcoming reminders from server API
     */
    loadReminders() {
        fetch('/api/upcoming-reminders/')
            .then(response => {
                if (!response.ok) {
                    // User might not be logged in, that's fine
                    return null;
                }
                return response.json();
            })
            .then(data => {
                if (data && data.reminders) {
                    this.reminders = data.reminders;
                    console.log(`📋 Loaded ${data.reminders.length} upcoming reminders`);
                    // Check immediately after loading
                    this.checkReminders();
                }
            })
            .catch(error => {
                // Silent fail - API might not be accessible
                console.log('ℹ️ Could not load reminders (user might not be logged in)');
            });
    }

    /**
     * Check if any reminders are due and show notifications
     */
    checkReminders() {
        const now = new Date();

        for (const reminder of this.reminders) {
            const sessionStart = new Date(reminder.session_start);

            // Check if this session is starting in the next 1 minute
            const timeUntilSession = sessionStart - now;
            const oneMinuteInMs = 60 * 1000;
            const twoMinutesInMs = 2 * 60 * 1000;

            // If session starts within the next 1 minute and we haven't notified yet
            if (timeUntilSession > 0 && timeUntilSession < oneMinuteInMs) {
                if (!this.notifiedSessions.has(reminder.id)) {
                    this.showNotification(reminder);
                    this.notifiedSessions.add(reminder.id);
                    this.saveToStorage();
                }
            }

            // Also check if we JUST missed it (within last 2 minutes)
            // This handles cases where the page wasn't open
            else if (timeUntilSession < 0 && timeUntilSession > -twoMinutesInMs) {
                if (!this.notifiedSessions.has(reminder.id)) {
                    this.showNotification(reminder);
                    this.notifiedSessions.add(reminder.id);
                    this.saveToStorage();
                }
            }
        }
    }

    /**
     * Show a browser notification for a session
     */
    showNotification(reminder) {
        // Check if notifications are supported and enabled
        if (!('Notification' in window)) {
            console.log('Browser does not support notifications');
            return;
        }

        if (Notification.permission !== 'granted') {
            console.log('Notification permission not granted');
            return;
        }

        // Format the message based on session type
        let title = '📚 Study Reminder';
        let message = '';
        let icon = '/static/images/logo.webp';

        if (reminder.session_type === 'break') {
            title = '☕ Time for a Break';
            message = `Take a ${reminder.duration_minutes}-minute break!`;
        } else {
            title = '📚 Study Session Starting';
            message = `${reminder.subject_name} - ${reminder.duration_minutes} minutes\n(Day ${reminder.day_number})`;
        }

        // Create and show the notification
        try {
            const notification = new Notification(title, {
                body: message,
                icon: icon,
                badge: icon,
                tag: `reminder-${reminder.id}`, // Replace previous notification with same tag
                requireInteraction: true, // Requires user to close it
                timestamp: new Date(reminder.session_start).getTime()
            });

            // Handle notification click
            notification.onclick = () => {
                // Focus on the app window if possible
                window.focus();
                notification.close();
            };

            console.log(`✅ Notification shown: ${title}`);
        } catch (error) {
            console.error('Error showing notification:', error);
        }
    }

    /**
     * Save notified sessions to localStorage
     * This prevents duplicate notifications across page refreshes
     */
    saveToStorage() {
        try {
            localStorage.setItem(
                'notifiedSessions',
                JSON.stringify(Array.from(this.notifiedSessions))
            );
        } catch (error) {
            console.log('Could not save to localStorage');
        }
    }

    /**
     * Load previously notified sessions from localStorage
     */
    loadFromStorage() {
        try {
            const stored = localStorage.getItem('notifiedSessions');
            if (stored) {
                this.notifiedSessions = new Set(JSON.parse(stored));
            }
        } catch (error) {
            console.log('Could not load from localStorage');
        }
    }

    /**
     * Clear all notifications (useful for testing)
     */
    clearAllNotifications() {
        this.notifiedSessions.clear();
        this.saveToStorage();
        console.log('✅ Cleared all notified sessions');
    }
}

// Initialize when document is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        window.globalReminders = new GlobalReminders();
    });
} else {
    // Document already loaded
    window.globalReminders = new GlobalReminders();
}
