-- Use the vector PDF companion for diagrams in the printed book.
function Image(image)
  if FORMAT:match("latex") then
    image.src = image.src:gsub("%.svg$", ".pdf")
  end
  return image
end

-- Keep explanatory figures beside their argument rather than inside an earlier
-- code listing split across pages. The template already loads the float package.
function Figure(figure)
  local technical = false
  figure:walk({Image = function(image)
    for _, class in ipairs(image.classes) do
      if class == "technical-figure" then technical = true end
    end
  end})
  if FORMAT:match("latex") and technical then
    return {pandoc.RawBlock("latex", "\\begingroup\\floatplacement{figure}{H}"),
            figure, pandoc.RawBlock("latex", "\\endgroup")}
  end
end

-- Chapters are read out of numerical order (1, 2, 3, 5, 4, 6, 11, ...), and
-- their headings carry their own numbers. Give LaTeX's chapter counter the same
-- number, so that a figure in Chapter 6 is labelled 6.k and not by position.
-- The counter is set before the heading; \chapter then steps it to N. The
-- front matter becomes chapter 0, which keeps hyperlink targets unique.
function Header(header)
  if FORMAT:match("latex") and header.level == 2 then
    local n = pandoc.utils.stringify(header):match("^Chapter (%d+):")
    local before = n and (tonumber(n) - 1) or -1
    return {pandoc.RawBlock("latex",
              "\\setcounter{chapter}{" .. before .. "}"), header}
  end
end
