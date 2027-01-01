# Spin City

**A year on GitHub as a city above the clouds. Every lit window is one contribution, and behind every lit window somebody is at home.**

<a href="https://wesleysmyth.github.io/spin-city/?user=wesleysmyth&dive">
  <img alt="A flight from a whole city above the clouds to one of its windows. Somebody waves. The screen behind them shows the whole city, the flight goes on into that screen, and everything begins again" src="docs/endless.webp" width="100%">
</a>

That flight has no cut and no end. Nothing in it is a model, a texture or a photograph: the towers, the people, the cats, the clouds and the planet are worked out by plain JavaScript, without any packages, from one thing only: the public calendar of contributions.

**[Build yours in the browser.](https://wesleysmyth.github.io/spin-city/)** Type a GitHub name, that is all. No login. Then press *Dive without end*.

## Look closer

<table>
  <tr>
    <td width="50%"><img alt="The whole city" src="docs/closer-1.jpg"><br>The whole year: 39,984 lit windows</td>
    <td width="50%"><img alt="Towers with the dates of their days, drones, and the terrace of the Saturdays" src="docs/closer-2.jpg"><br>12 times closer</td>
  </tr>
  <tr>
    <td><img alt="One tower, with a room behind each lit window" src="docs/closer-3.jpg"><br>60 times closer</td>
    <td><img alt="One room with a desk, a rubber duck on the screen, and somebody who works" src="docs/closer-4.jpg"><br>250 times closer: one contribution</td>
  </tr>
</table>

## Put it on your profile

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

The city is built again every night, in your own repository. `city.svg` is the picture with moving traffic, `city.jpg` a still that is 3,840 pixels wide. They lie in a branch of their own that always has a single commit, so your repository doesn't grow. The Action refuses to write to your main branch, or to any branch that it didn't make itself.

## How to read it

| In the city | On GitHub |
|---|---|
| A lit window | One contribution. There are exactly as many as GitHub counts, and nothing else looks like one |
| A tower | A day. It wears its date as a neon sign |
| The seven terraces | The weekdays, from Sunday at the top to Saturday at the edge. Their names are on the walls |
| Once around | The year. Today is in front, with a crane, because it isn't finished. The stream of light is where the year ends and begins |
| The colour | The time of the year, from sea green to gold |
| A park | A day off |
| A bridge between two towers | Two days in a row |
| A gate over the ring road | The first of a month |
| The people | Most of them work. Some look out of the window, and half of those wave. One in twenty is a cat |

## Good to know

- GitHub shows private contributions as part of the number if you have allowed that in your profile. The city knows only that number, never what it was.
- The page in the browser asks the open service [github-contributions-api.jogruber.de](https://github.com/grubersjoe/github-contributions-api) for the calendar, so the name you type goes there. The Action asks GitHub itself.
- The page needs WebGL 2. Everything is worked out on your own computer.
- GitHub switches scheduled workflows off when nothing has happened in a public repository for 60 days. If your city stands still, switch it on again on the *Actions* tab.
- Inputs of the Action: `user` (without it, the owner of the repository), `year` (a calendar year such as `2025`; without it, the last 365 days), `branch` (without it, `spin-city`) and `width` (without it, 3840).
- On the command line: `node draw.mjs YOU`, or `node draw.mjs YOU 2025`. And `node film.mjs YOU` draws the flight as a film. That needs ffmpeg and some hours.

## How it works

Plain JavaScript without any packages or build step. The page, the Action and the command line share the files in [`src`](src).

- `scene.js` is the plan: which tower stands where, and which of its windows are lit. `details.js` and `walls.js` add everything that one finds only from near. For a busy year that makes some 60,000 pieces, and every one of them is a prism.
- `rays.js`, `trace.js` and `surface.js` are a ray tracer. It sends two rays through every pixel, looks for the pixels that differ from their neighbours, and sends ten more through those.
- `room.js` is the room behind a window. Nothing about it is stored: who is at home, what hangs on the wall and what is on the screen follows from the number of the window. So there can be forty thousand of them.
- `clouds.js` and `sky.js` make the weather and the planet, `finish.js` the traffic, the glow and the colours, and `jpeg.js` the file.
- `flight.js` is the flight without an end. It picks the window, and whoever lives there gets up and waves. Somewhere in the picture is a window, behind it a screen, and on the screen the picture, with the window in it. There is exactly one point that lies at the same place in all of them. The camera flies to that point.
- `page/` has the same city once more for graphics cards, in real time.

`node --test` runs the tests. One of them counts the windows.
