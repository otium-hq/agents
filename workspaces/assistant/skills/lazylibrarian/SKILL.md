---
name: lazylibrarian
description: Find and fetch books for the owner, as audiobooks by default, in LazyLibrarian (HTTP API); downloads go through SABnzbd and land in Audiobookshelf
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl"], "env": ["LAZYLIBRARIAN_URL", "LAZYLIBRARIAN_API_KEY"] },
        "primaryEnv": "LAZYLIBRARIAN_API_KEY",
      },
  }
---

# LazyLibrarian

Ebooks and audiobooks. Mark a book wanted and LazyLibrarian searches the indexers, grabs it, and files it into the Books or Audiobooks library in Audiobookshelf. One endpoint, `$LAZYLIBRARIAN_URL/api`, with `cmd=` and parameters in the query string; most replies are JSON, some are `OK`.

```bash
L="$LAZYLIBRARIAN_URL/api?apikey=$LAZYLIBRARIAN_API_KEY"
curl -s "$L&cmd=findBook&name=project%20hail%20mary"            # find it: bookname, authorname, bookid
curl -s "$L&cmd=addBook&id=OL21745884W&wait=1"                   # add it to the database
curl -s "$L&cmd=queueBook&id=OL21745884W&type=AudioBook"         # mark it wanted: eBook (default) or AudioBook
curl -s "$L&cmd=searchBook&id=OL21745884W&type=AudioBook"        # search now instead of waiting
```

A book request is an audiobook request: queue `type=AudioBook` unless the owner says ebook, then `searchBook` with `wait=1`. If the book isn't in `getSnatched` afterwards, there's no audiobook out there: queue and search the `eBook` too. Every ebook without an audiobook is voiced automatically (starts within 15 minutes; a long book takes a few hours) and then shows up in Audiobookshelf.

| cmd | What it does |
|---|---|
| `findBook&name=`, `findAuthor&name=` | search to add |
| `getWanted`, `getSnatched` | wanted, and grabbed but not yet imported |
| `getAllBooks&status=` / `&audiostatus=` | the library: `Open` means downloaded |
| `unqueueBook&id=&type=` | stop wanting it |
| `getIndex`, `removeAuthor&id=` | authors; the stored AuthorID can differ from the `findBook` one |
| `help` | every command (HTML) |

Never call `removeAuthor` unless the owner says so in this conversation.
