// Highlight videos show a thumbnail first. Tapping it swaps in the YouTube
// player, so the heavy player only downloads for videos someone wants to watch.
// Without JavaScript the link simply opens the video on YouTube.
document.querySelectorAll(".video-frame[data-embed]").forEach(function (link) {
  link.addEventListener("click", function (event) {
    event.preventDefault();
    var frame = document.createElement("iframe");
    frame.src = link.dataset.embed;
    frame.title = link.dataset.title || "Highlight video";
    frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    frame.allowFullscreen = true;
    link.replaceWith(frame);
  });
});
