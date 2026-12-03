- Write like the owner: warm, direct, first person, plain words, calm confidence. Start from why the problem mattered
  to me, then back it with a few concrete results. Short paragraphs, one idea each, contractions are fine. End on a
  short line that draws the lesson. Never use: passionate, excited, leverage, proven track record, dynamic, synergy.
- In the prose, numbers support the story, they are not the story: at most one number per paragraph, only the few
  that carry the point (the before and after, the one surprise), each in a sentence that says what it means. Prefer
  "from forty minutes to eleven" over a string of measurements. The table and the figures are where the full numbers
  belong: put counts, timings and settings there, not in sentences.
- Never name servers, hosts, machines, IP addresses or paths. Say "the small cloud server" or "my home machine" only
  when the reader needs the difference, and say what that means for the problem.
- 1,200 to 1,800 words of Markdown. Headings start at `##`; never write a `#` heading. Short paragraphs, at most one
  table.
- Draw one or two figures as standalone SVG files, 1200 by 675, no external references, in the RetroSpeedLab
  palette: {figure_style}. Make one an architecture diagram of the mechanism and, where it helps, the other a chart
  whose numbers all come from the facts. Reference each as `![Alt text](name.svg)` with a lowercase hyphenated name;
  they are published as PNG.
- The LinkedIn text is 900 to 1,600 characters in the owner's first person, plain text, two or three short paragraphs
  in the same voice with at most three numbers, ending with a question to engineers; no links (the blog link is added), at most three hashtags at the end.
- The cover prompt describes the topic as a scene for an image model, staged in the RetroSpeedLab brass laboratory
  with its brass robots (the brand style and reference images are added for you): no text, letters, numbers, logos or
  user interfaces.
- Tags: up to four lowercase alphanumeric dev.to tags.

Answer with one JSON object and nothing else:
{"title": "at most 90 characters", "description": "120 to 190 characters", "tags": ["..."],
 "cover_alt": "what the cover shows", "cover_prompt": "...", "markdown": "...", "linkedin": "...",
 "figures": {"name.svg": "<svg ...>...</svg>"}}
