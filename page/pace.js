// As sharp as the card can do smoothly. Every picture says how long it took; now and then another size is tried.
const { min, max, sqrt } = Math;
export function paceOf() {
  let slow = 16,
    seen = 0,
    tried = null,
    least = 0,
    calm = 0,
    before = 0,
    patience = 4;
  return {
    // ms: since the last picture. best: as sharp as the screen is. diving: then the view changes all the time, and smooth comes before sharp
    next(scale, ms, best, diving = false) {
      slow += (min(ms, slow * 2) - slow) * 0.06;
      if (++seen < (before ? 12 : 45)) return scale;
      seen = 0;
      if (diving) patience = 4; // a single stall counts as two pictures at most
      if (tried && !diving && slow > tried.slow * 0.88) {
        least = tried.scale;
        tried = null;
        return least;
      } // smaller, and no faster: something else is holding it up, so it gets its size back
      if (before && slow > 20) {
        const s = before;
        before = calm = 0;
        patience *= 10;
        return s;
      } // too much: back at once, and the next try is a long way off
      calm = !diving && slow < 17.5 && scale < best ? calm + 1 : 0;
      before = 0;
      if (calm >= patience) {
        calm = patience - 2;
        before = scale;
        return min(best, scale * 1.15);
      } // a screen shows 60 pictures a second at most, so one can't see how much quicker the card could be
      const floor = max(min(0.5, best), diving ? best * 0.45 : least);
      tried = null;
      if (slow > 22 && scale > floor) {
        tried = { scale, slow };
        return max(floor, scale * min(0.9, max(0.6, sqrt(16 / slow))));
      }
      return slow < 13 && scale < best ? min(best, scale * 1.08) : scale;
    },
    get slow() {
      return slow;
    },
  };
}
