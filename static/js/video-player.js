/* ==========================================================================
   Malandula Enterprise — lightweight custom video player
   No autoplay on page load. MP4 uses native HTML5 controls via our own UI;
   YouTube embeds are only created after the visitor presses play.
   ========================================================================== */
(function () {
    'use strict';

    function formatTime(value) {
        if (!isFinite(value) || value < 0) {
            return '0:00';
        }
        var minutes = Math.floor(value / 60);
        var seconds = Math.floor(value % 60);
        return minutes + ':' + (seconds < 10 ? '0' + seconds : seconds);
    }

    document.querySelectorAll('[data-video-player]').forEach(function (player) {
        var type = player.getAttribute('data-player-type');

        /* ---------- YouTube: load the iframe only on click ---------- */
        if (type === 'youtube') {
            var poster = player.querySelector('[data-youtube-poster]');
            var playButton = player.querySelector('[data-youtube-play]');
            var frame = player.querySelector('[data-youtube-frame]');
            var iframe = player.querySelector('[data-youtube-iframe]');
            var embedUrl = player.getAttribute('data-embed-url') || '';

            if (!poster || !playButton || !frame || !iframe || !embedUrl) {
                return;
            }

            playButton.addEventListener('click', function () {
                iframe.src = embedUrl + '&autoplay=1&playsinline=1';
                poster.hidden = true;
                frame.hidden = false;
                iframe.focus();
            });
            return;
        }

        /* ---------- HTML5 video with custom controls ---------- */
        if (type !== 'html5') {
            return;
        }

        var video = player.querySelector('.player-video');
        var bigPlay = player.querySelector('[data-video-play]');
        var playToggle = player.querySelector('[data-play-toggle]');
        var progress = player.querySelector('[data-progress]');
        var currentTime = player.querySelector('[data-current]');
        var durationLabel = player.querySelector('[data-duration]');
        var volume = player.querySelector('[data-volume]');
        var muteToggle = player.querySelector('[data-mute-toggle]');
        var fullscreenButton = player.querySelector('[data-fullscreen]');
        var errorBox = player.querySelector('[data-player-error]');

        if (!video) {
            return;
        }

        function showError() {
            if (errorBox) {
                errorBox.hidden = false;
            }
            if (bigPlay) {
                bigPlay.hidden = true;
            }
        }

        function setPlayIcon(playing) {
            if (!playToggle) {
                return;
            }
            var icon = playToggle.querySelector('i');
            if (!icon) {
                return;
            }
            icon.className = playing ? 'fa-solid fa-pause' : 'fa-solid fa-play';
            playToggle.setAttribute('aria-label', playing ? 'Pause video' : 'Play video');
        }

        function setVolumeIcon(muted) {
            if (!muteToggle) {
                return;
            }
            var icon = muteToggle.querySelector('i');
            if (!icon) {
                return;
            }
            icon.className = muted ? 'fa-solid fa-volume-xmark' : 'fa-solid fa-volume-high';
            muteToggle.setAttribute('aria-label', muted ? 'Unmute video' : 'Mute video');
        }

        var waitingForPlayback = false;

        function attemptPlayback() {
            waitingForPlayback = false;
            if (video.error) {
                showError();
                return;
            }
            // A click can arrive before the first frames are buffered. Retry
            // on canplay instead of treating that normal delay as a failure.
            if (video.readyState < 2) {
                waitingForPlayback = true;
                video.addEventListener('canplay', attemptPlayback, { once: true });
                return;
            }
            var attempt = video.play();
            if (attempt && typeof attempt.catch === 'function') {
                attempt.catch(function () {
                    if (video.error) {
                        showError();
                    } else if (!waitingForPlayback && video.readyState < 2) {
                        waitingForPlayback = true;
                        video.addEventListener('canplay', attemptPlayback, { once: true });
                    }
                });
            }
        }

        function togglePlay() {
            if (video.paused || video.ended) {
                attemptPlayback();
            } else {
                video.pause();
            }
        }

        if (bigPlay) {
            bigPlay.addEventListener('click', togglePlay);
        }
        if (playToggle) {
            playToggle.addEventListener('click', togglePlay);
        }

        video.addEventListener('play', function () {
            setPlayIcon(true);
            if (bigPlay) {
                bigPlay.hidden = true;
            }
            if (errorBox) {
                errorBox.hidden = true;
            }
        });

        video.addEventListener('pause', function () {
            setPlayIcon(false);
            if (bigPlay) {
                bigPlay.hidden = false;
            }
        });

        video.addEventListener('ended', function () {
            setPlayIcon(false);
            if (bigPlay) {
                bigPlay.hidden = false;
            }
        });

        video.addEventListener('loadedmetadata', function () {
            if (durationLabel) {
                durationLabel.textContent = formatTime(video.duration);
            }
        });

        video.addEventListener('timeupdate', function () {
            if (!isFinite(video.duration) || video.duration <= 0) {
                return;
            }
            var percent = (video.currentTime / video.duration) * 100;
            if (progress) {
                progress.value = percent;
            }
            if (currentTime) {
                currentTime.textContent = formatTime(video.currentTime);
            }
        });

        video.addEventListener('error', showError);
        var source = video.querySelector('source');
        if (source) {
            source.addEventListener('error', showError);
        }

        if (progress) {
            progress.addEventListener('input', function () {
                if (!isFinite(video.duration) || video.duration <= 0) {
                    return;
                }
                video.currentTime = (Number(progress.value) / 100) * video.duration;
                if (currentTime) {
                    currentTime.textContent = formatTime(video.currentTime);
                }
            });
        }

        if (volume) {
            volume.addEventListener('input', function () {
                video.volume = Number(volume.value);
                video.muted = video.volume === 0;
                setVolumeIcon(video.muted);
            });
        }

        if (muteToggle) {
            muteToggle.addEventListener('click', function () {
                video.muted = !video.muted;
                setVolumeIcon(video.muted);
                if (volume && !video.muted) {
                    volume.value = String(video.volume);
                }
            });
        }

        if (fullscreenButton) {
            fullscreenButton.addEventListener('click', function () {
                var request = player.requestFullscreen || player.webkitRequestFullscreen;
                var exit = document.exitFullscreen || document.webkitExitFullscreen;
                if (document.fullscreenElement || document.webkitFullscreenElement) {
                    if (exit) {
                        exit.call(document);
                    }
                } else if (request) {
                    var result = request.call(player);
                    if (result && typeof result.catch === 'function') {
                        result.catch(function () { /* Fullscreen denied by browser. */ });
                    }
                }
            });
        }

        video.volume = volume ? Number(volume.value) : 1;
        setPlayIcon(false);
        setVolumeIcon(false);
    });
})();
