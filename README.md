# Spin City

**A year on GitHub as a city above the clouds. Every lit window is one contribution, and behind every lit window somebody is at home.**

<a href="https://wesleysmyth.github.io/spin-city/?user=wesleysmyth&dive">
  <picture>
    <source media="(min-width: 768px)" srcset="docs/endless.webp">
    <img alt="A flight from a whole city above the clouds to one of its windows. Somebody waves. The screen behind them shows the whole city, the flight goes on into that screen, and everything begins again" src="docs/endless-small.webp" width="100%">
  </picture>
</a>

That flight has no cut and no end. Nothing in it is a ready-made model, a picture file or a photograph: the towers, the people, the cats, the clouds and the planet are all worked out by plain JavaScript, without any packages. What stands where, and who lives there, follows from two things only: a name on GitHub, and its public calendar of contributions.

**[Build yours in the browser.](https://wesleysmyth.github.io/spin-city/)** Type a GitHub name, that is all. No login. Then press *Dive without end*.

*Visit one light* goes to a single contribution and looks in at the window. *4K picture* saves your city as a wallpaper, and *earlier years* lists the years before, each of them a city of its own.

## Look closer

![The whole city above the clouds, with a ringed planet behind it](docs/closer-1.jpg)

The whole year: 39,984 lit windows.

![A tower with a room behind each lit window, the beam of light from the middle of the city, and the towers of spring far behind](docs/closer-2.jpg)

The same city, 20 times closer. This tower is November 30.

![Somebody in a red shirt waves from a room full of books. On the screen on their desk is the whole city. The neighbour below is at work, with a cat on the floor](docs/closer-3.jpg)

70 times closer. One window, one contribution.

![A desk behind the glass. On the screen is the whole city, behind it a bookcase: one can read PLAN B, NOT A BUG, MERGE and eight volumes of P VS NP on the backs of the books](docs/closer-4.jpg)

300 times closer, and through the glass. You can read the books, and no two shelves are alike.

## A quiet year is a forest

| 60 contributions | 350 | 1,400 |
|---|---|---|
| [![A terraced hill of trees with a few small towers](docs/year-60.jpg)](docs/year-60.jpg) | [![Terraces full of trees, with small towers between them and a few tall ones](docs/year-350.jpg)](docs/year-350.jpg) | [![Woods and a small town, with three very tall towers on one side](docs/year-1400.jpg)](docs/year-1400.jpg) |

Every day off is a park. In a quiet year the windows are larger, so that one can see each of them from afar. (These three years are made up.)

## Put it on your profile

The page fills in these two steps for you: press *For your README* there. Or by hand:

**1.** In the repository that has your own name (`YOU/YOU`), add the file `.github/workflows/city.yml`:

```yaml
name: Spin City
on:
  schedule:
    - cron: "41 4 * * *" # every night
  workflow_dispatch:
  push:
    paths: [.github/workflows/city.yml]
permissions:
  contents: write # for the branch "spin-city", which holds the two pictures
concurrency: spin-city # one drawing at a time
jobs:
  city:
    runs-on: ubuntu-latest
    steps:
      - uses: wesleysmyth/spin-city@v1
```

**2.** When it has run, put these lines into your README, with your name for `YOU`:

```html
<a href="https://wesleysmyth.github.io/spin-city/?user=YOU">
  <img alt="My year on GitHub as a city above the clouds: every lit window is one contribution" src="https://raw.githubusercontent.com/YOU/YOU/spin-city/city.svg" width="100%">
</a>
```

The Action is on the [GitHub Marketplace](https://github.com/marketplace/actions/spin-city-contributions) as *Spin City Contributions*. It builds the city again every night, in your own repository. `city.svg` is the picture with moving traffic, `city.jpg` a still that is 3,840 pixels wide. They lie in a branch of their own that always has a single commit, so a clone of your repository doesn't grow. The Action refuses to write to your default branch, or to any branch that has a history or holds other files.

## How to read it

| In the city | On GitHub |
|---|---|
| A lit window | One contribution. There are exactly as many as GitHub counts, and behind each of them somebody is at home |
| A tower | A day. All but the low ones wear their date as a neon sign |
| The seven terraces | The weekdays, from Sunday at the top to Saturday at the edge. Their names are on the walls |
| Once around | The year. The last day is in front, with a crane that brings the next window. The stream of light is where the year ends and begins |
| The colour | How long ago it was, from sea green on the first day to gold on the last |
| A park | A day off |
| A bridge between two towers | Two days in a row, where there is room for one |
| A gate over the ring road | The first of a month, but not in the first week of the year |
| The number above a window | The floor, and which window it is there. Each block of a tower counts for itself |
| The people | Most of them work. Some look out of the window, and half of those wave. In one room in twenty only a cat is at home |

## Good to know

- Too few lights? Private contributions only count if your profile shows them: press *Contribution settings* above your calendar there, then *Private contributions*. The page may need an hour to notice. The city knows only the number, never what it was.
- The page asks the open service [github-contributions-api.jogruber.de](https://github.com/grubersjoe/github-contributions-api) for the calendar, and so does the command line: the name you type goes there. When it has trouble, they ask a [second one](https://github.com/kawarimidoll/deno-github-contributions-api). The Action asks GitHub itself. *For your README* asks GitHub whether the repository `YOU/YOU` is there.
- The page needs WebGL 2. Everything is worked out on your own computer.
- GitHub switches scheduled workflows off when nothing has happened in a public repository for 60 days. If your city stands still, switch it on again on the *Actions* tab.
- Inputs of the Action: `user` (without it, the owner of the repository), `year` (a calendar year such as `2025`; without it, the last 365 days), `branch` (without it, `spin-city`), `width` (640 to 7680; without it, 3840) and `token` (without it, the one that GitHub gives to every workflow).
- On the command line: `node draw.mjs YOU`, or `node draw.mjs YOU 2025`. And `node film.mjs YOU` draws the flight as a film. That needs ffmpeg and some hours. With `3x` at the end it flies three rounds, each of them from another side of the city.

## How it works

Plain JavaScript without any packages or build step. The page, the Action and the command line share the files in [`src`](src).

- `scene.js` is the plan: which tower stands where, and which of its windows are lit. `details.js` and `walls.js` add the parks, the bridges, the crane, and all the small things that one finds only from near. For a busy year that makes some 60,000 pieces, and every one of them is a simple upright shape: four sides, eight, or round.
- `rays.js`, `trace.js` and `surface.js` are a ray tracer. For the still it sends two rays through every pixel, looks for the pixels that differ from their neighbours, and sends ten more through those.
- `room.js` is the room behind a window. Nothing about it is stored: who is at home, what hangs on the wall and what is on the screen follows from the number of the window. So there can be forty thousand of them.
- `facade.js` is the wall around it: frames with their screws, rivets, vents, pipes, the number of the room, and the light that falls out of it. Walls without windows have a door and a lamp on every floor with steel stairs between them, or a ladder in a cage, fans, or pipes. It is written down once, in words that both a processor and a graphics card understand. So is `shelf.js`, the books: their bindings, the paper one sees from above, and the titles.
- `clouds.js` and `sky.js` make the weather and the planet, `finish.js` the traffic, the glow and the colours, and `jpeg.js` the file.
- `flight.js` is the flight without an end. It picks the window, and whoever lives there gets up and waves. Somewhere in the picture is a window, behind it a screen, and on the screen the picture, with the window in it. There is exactly one point that lies at the same place in all of them. The camera flies to that point. On the page the screen shows the city from another side each time, because from one side most of the year is hidden. So every round goes to a day where the flight was not yet.
- `page/` has the same city once more for graphics cards, in real time.

`node --test` runs the tests. One of them counts the windows.
