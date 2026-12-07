// The product uses the Mac's own fonts. They are loaded from public/fonts, and no frame
// is drawn until both are ready.

import { cancelRender, continueRender, delayRender, staticFile } from "remotion";

const waiting = delayRender("fonts");

Promise.all(
  [
    ["ClearSans", "fonts/sans.ttf"],
    ["ClearMono", "fonts/mono.ttf"],
  ].map(async ([family, file]) => {
    const font = new FontFace(family, `url(${staticFile(file)})`, { weight: "100 900" });
    document.fonts.add(await font.load());
  }),
).then(
  () => continueRender(waiting),
  (error) => cancelRender(error),
);
