/*    _
 | | | | mu
 | |_| | (c) 2026 all rights reserved
 | ._,_| https://github.com/brodyking/mu
 |_|
*/

/*
  Contents
    1. Queue model
    2. Moving through the queue
    3. Reading the queue
    4. Editing the queue

  Queues are plain { ids, pos } objects. Every function returns a new
  queue instead of mutating the one passed in.
*/


/* ==========================================================================
   1. Queue model
   ========================================================================== */

const Queue = {
  ids: [],
  pos: 0,
};

const queueCreate = (ids = [], pos = 0) => ({
  ...Queue,
  ids,
  pos,
});


/* ==========================================================================
   2. Moving through the queue
   ========================================================================== */

const queueIndexInBounds = (queue, index) =>
  index >= 0 && index < queue.ids.length;

const queueNext = (queue) => {
  if (queueIndexInBounds(queue, queue.pos + 1)) {
    return { ...queue, pos: queue.pos + 1 };
  }
  return { ...queue };
};

const queuePrevious = (queue) => {
  if (queueIndexInBounds(queue, queue.pos - 1)) {
    return { ...queue, pos: queue.pos - 1 };
  }
  return { ...queue };
};

const queueJumpTo = (queue, index) => {
  if (queueIndexInBounds(queue, index)) {
    return { ...queue, pos: index };
  }
  return { ...queue };
};


/* ==========================================================================
   3. Reading the queue
   ========================================================================== */

const queueGetCurrent = (queue) => {
  return queueIndexInBounds(queue, queue.pos) ? queue.ids[queue.pos] : null;
};

const queueGetUpcoming = (queue) => {
  return queue.ids.slice(queue.pos + 1);
};

const queueGetPast = (queue) => {
  return queue.ids.slice(0, queue.pos);
};


/* ==========================================================================
   4. Editing the queue
   ========================================================================== */

const queueInsert = (queue, id, pos) => {
  if (queueIndexInBounds(queue, pos)) {
    const newIds = [...queue.ids];
    newIds.splice(pos, 0, id);
    return { ...queue, ids: newIds };
  }
  return { ...queue };
};

const queueAppend = (queue, id) => {
  return { ...queue, ids: [...queue.ids, id] };
};
