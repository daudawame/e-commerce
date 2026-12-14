/* Learning Centre booking helper: programme -> session filtering and autofill. */
(function () {
    'use strict';

    var dataNode = document.getElementById('learning-sessions-data');
    var programmeSelect = document.querySelector('[data-programme-select]');
    var sessionSelect = document.querySelector('[data-session-select]');

    if (!dataNode || !programmeSelect || !sessionSelect) {
        return;
    }

    var sessions = [];
    try {
        sessions = JSON.parse(dataNode.textContent || '[]');
    } catch (error) {
        return;
    }

    var dateInput = document.getElementById('id_preferred_date');
    var timeInput = document.getElementById('id_preferred_time');
    var typeSelect = document.getElementById('id_training_type');
    var locationInput = document.getElementById('id_location');
    var participantsInput = document.getElementById('id_participants');
    var helpText = document.querySelector('[data-session-help]');
    var summary = document.querySelector('[data-booking-summary]');

    var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
        'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

    function formatDate(value) {
        var parts = String(value || '').split('-');
        if (parts.length !== 3) {
            return value || '';
        }
        return parts[2] + ' ' + months[Number(parts[1]) - 1] + ' ' + parts[0];
    }

    function formatTime(value) {
        var parts = String(value || '').split(':');
        if (parts.length < 2) {
            return value || '';
        }
        var hour = Number(parts[0]);
        var suffix = hour >= 12 ? 'PM' : 'AM';
        var twelve = hour % 12 || 12;
        return twelve + ':' + parts[1] + ' ' + suffix;
    }

    function findSession() {
        var id = sessionSelect.value;
        if (!id) {
            return null;
        }
        for (var i = 0; i < sessions.length; i += 1) {
            if (String(sessions[i].id) === String(id)) {
                return sessions[i];
            }
        }
        return null;
    }

    function setSelectedSession(id) {
        for (var i = 0; i < sessionSelect.options.length; i += 1) {
            var option = sessionSelect.options[i];
            option.selected = option.value === String(id);
        }
    }

    function applySession() {
        var session = findSession();
        if (!session) {
            if (dateInput) { dateInput.value = ''; }
            if (timeInput) { timeInput.value = ''; }
            if (helpText) { helpText.textContent = 'Select a programme and session to see the latest details.'; }
            if (summary) { summary.textContent = 'No session selected yet.'; }
            return;
        }

        if (dateInput) { dateInput.value = session.date; }
        if (timeInput) { timeInput.value = session.start_time; }
        if (typeSelect) { typeSelect.value = session.training_type; }
        if (locationInput) { locationInput.value = session.location; }

        if (participantsInput) {
            var seats = Math.max(1, Number(session.seats) || 1);
            participantsInput.max = String(seats);
            if (Number(participantsInput.value) > seats) {
                participantsInput.value = String(seats);
            }
        }

        var detail = session.title + ' — ' + formatDate(session.date) + ', ' +
            formatTime(session.start_time) + ' to ' + formatTime(session.end_time) +
            ' at ' + session.location;
        if (helpText) {
            helpText.textContent = detail + '. ' + session.seats + ' place' +
                (session.seats === 1 ? '' : 's') + ' left.';
        }
        if (summary) {
            summary.textContent = detail + '. ' + session.programme_name + '.';
        }
    }

    function applyProgrammeDefaults() {
        if (sessionSelect.value) {
            applySession();
            return;
        }
        var programmeId = programmeSelect.value;
        for (var i = 0; i < sessions.length; i += 1) {
            if (String(sessions[i].programme) === String(programmeId)) {
                if (typeSelect) { typeSelect.value = sessions[i].training_type; }
                if (locationInput && !locationInput.value) { locationInput.value = sessions[i].location; }
                break;
            }
        }
        if (helpText) {
            helpText.textContent = programmeId
                ? 'Choose one of the listed sessions to fill in the date, time and venue.'
                : 'Select a programme and session to see the latest details.';
        }
    }

    function filterSessions() {
        var programmeId = programmeSelect.value;
        var selected = sessionSelect.value;
        var selectedStillVisible = false;

        for (var i = 0; i < sessionSelect.options.length; i += 1) {
            var option = sessionSelect.options[i];
            if (!option.value) {
                continue;
            }
            var visible = !programmeId || String(option.dataset.programme) === String(programmeId);
            option.hidden = !visible;
            option.disabled = !visible;
            if (visible && option.value === selected) {
                selectedStillVisible = true;
            }
        }

        if (!selectedStillVisible) {
            setSelectedSession('');
        }
        applyProgrammeDefaults();
    }

    function buildSessionOptions() {
        var initialSession = sessionSelect.value;
        var placeholderText = 'Choose an available session';
        if (sessionSelect.options.length && !sessionSelect.options[0].value) {
            placeholderText = sessionSelect.options[0].textContent || placeholderText;
        }

        sessionSelect.innerHTML = '';
        sessionSelect.appendChild(new Option(placeholderText, ''));

        for (var i = 0; i < sessions.length; i += 1) {
            var session = sessions[i];
            var option = new Option(session.label, String(session.id));
            option.dataset.programme = String(session.programme);
            option.dataset.date = session.date;
            option.dataset.time = session.start_time;
            option.dataset.type = session.training_type;
            option.dataset.location = session.location;
            option.dataset.seats = String(session.seats);
            sessionSelect.appendChild(option);
        }
        setSelectedSession(initialSession);
    }

    if (dateInput) { dateInput.readOnly = true; }
    if (timeInput) { timeInput.readOnly = true; }
    buildSessionOptions();
    filterSessions();

    programmeSelect.addEventListener('change', filterSessions);
    sessionSelect.addEventListener('change', applySession);
}());
