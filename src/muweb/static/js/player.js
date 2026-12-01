/*    _
 | | | | mu
 | |_| | (c) 2026 all rights reserved
 | ._,_| https://github.com/brodyking/mu
 |_|
*/

/*
  Contents
    1. State
    2. Queue
    3. Transport (play, pause, skip, seek)
    4. Media session
    5. Audio events

  Owns the single <audio> element. UI updates are handed off to the
  hydratePlayer* functions in hydration.js.
*/


/* ==========================================================================
   1. State
   ========================================================================== */

const audio = new Audio();
const playerState = {
  queue: Queue
}
audio.preload = "metadata";

let playToken = 0;


/* ==========================================================================
   2. Queue
   ========================================================================== */

const playerCreateQueue = (ids, pos) => {
  playerState.queue = queueCreate(ids, pos)
}


/* ==========================================================================
   3. Transport (play, pause, skip, seek)
   ========================================================================== */

const playerPause = () => {
  audio.pause();
}

const playerResume = () => {
  audio.play();
}

const playerPlayCurrent = async () => {
  const myToken = ++playToken;
  const id = queueGetCurrent(playerState.queue);
  if (id === null) return;

  audio.src = `/api/tracks/${id}/audio`;
  try {
    document.getElementById("playerbar-loading").classList.remove("d-none")
    document.getElementById("playerbar-controls").classList.add("d-none")
    await audio.play()
    document.getElementById("playerbar-loading").classList.add("d-none");
    document.getElementById("playerbar-controls").classList.remove("d-none")
  } catch (err) {
    // interrupted by a newer load, ignore
    if (err.name !== "AbortError") {
      alert(err);
      throw err;
    }
  }

  if (myToken !== playToken) return; // a newer play request superseded this one
  playerSetNavigatorMetadata();
};

const playerPlayNext = async () => {
  playerState.queue = queueNext(playerState.queue)
  playerPlayCurrent(playerState.queue)

}

const playerPlayPrevious = async () => {
  playerState.queue = queuePrevious(playerState.queue)
  playerPlayCurrent(playerState.queue)
}

const playerScrubFromPlayerBar = (e) => {
  const el = e.currentTarget;
  const rect = el.getBoundingClientRect();
  const clickX = e.clientX - rect.left;
  const percentage = clickX / el.offsetWidth;
  const clickedValue = percentage * el.max;
  audio.currentTime = clickedValue * audio.duration;
};


/* ==========================================================================
   4. Media session
   ========================================================================== */

const playerSetNavigatorMetadata = async () => {
  navigator.mediaSession.metadata = new MediaMetadata({
    title: track.title,
    artist: track.artist,
    album: track.album,
    artwork: track.art_url ? [{ src: track.art_url }] : [{ src: "" }],
  });
  navigator.mediaSession.setActionHandler("nexttrack", () => { playerPlayNext() });
  navigator.mediaSession.setActionHandler("previoustrack", () => { playerPlayPrevious() });
}


/* ==========================================================================
   5. Audio events
   ========================================================================== */

audio.addEventListener("ended", () => {
  putIncrementPlaycount(queueGetCurrent(playerState.queue))
  playerPlayNext();
  hydratePlayerMetadata();
});


audio.addEventListener("play", () => {
  hydratePlayerPausedState(paused = false)
});

// Keep the play/pause button in sync
audio.addEventListener("pause", () => {
  hydratePlayerPausedState(paused = true)
});

audio.addEventListener('timeupdate', function() {
  // duration is NaN until metadata loads, and assigning NaN to a
  // <progress> throws, which leaves the bar stuck on the last track.
  const done = Number.isFinite(audio.duration) && audio.duration > 0
    ? audio.currentTime / audio.duration
    : 0;
  document.getElementById('playerbar-seekbar').value = done;

  function formatTime(totalSeconds) {

    if (totalSeconds != totalSeconds) {
      // Check if NaN
      return "00:00"
    }

    const minutes = Math.floor(totalSeconds / 60);
    const seconds = totalSeconds % 60;

    const paddedMinutes = String(minutes).split(".")[0].padStart(2, '0');
    const paddedSeconds = String(seconds).split(".")[0].padStart(2, '0');

    return `${paddedMinutes}:${paddedSeconds}`;
  }
  document.getElementById('playerbar-duration').innerText = `${formatTime(audio.currentTime)} / ${formatTime(audio.duration)}`;
});

audio.addEventListener('loadstart', () => {
  document.getElementById('playerbar-seekbar').value = 0;
  hydratePlayerMetadata();
  hydrateQueueTableIfActive();
});
