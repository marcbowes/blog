;;; publish.el -*- lexical-binding: t; -*-

;; Emit <span class="org-keyword"> instead of inline color styles so syntax
;; highlighting survives batch publishing (no frame → face-foreground returns
;; "unspecified-fg" in inline mode). Classes are styled in site.css.
(setq org-html-htmlize-output-type 'css)
(setq org-html-htmlize-font-prefix "org-")

;; Map lowercase "c" src blocks straight to c-mode. Otherwise Doom's lazy babel
;; loader does (require 'ob-c), which on a case-insensitive filesystem loads
;; ob-C.elc, then errors because it provides `ob-C', not `ob-c'.
(with-eval-after-load 'org-src
  (add-to-list 'org-src-lang-modes '("c" . c)))

(defun +blog/site-nav (_info)
  "Site nav header. Used as :html-preamble for the blog project."
  "<header class=\"site-nav\"><a href=\"index.html\">marc-bowes.com</a> <span class=\"sep\">/</span> <a href=\"rss.xml\">rss</a></header>")

;;; --------------------------------------------------------------------
;;; Link hygiene checks
;;;
;;; Rules:
;;;  1. HTML files: links to within the site must be relative.
;;;  2. External links are fine.
;;;  3. https://marc-bowes.com/... in HTML is wrong (use relative).
;;;     RSS gets an exception — RSS spec requires absolute URLs.
;;;  4. file: links never appear, except inside <pre>/<code> (e.g. AWS CLI's
;;;     `file://values.json` documentation syntax).
;;; --------------------------------------------------------------------

(require 'dom)

(defconst +blog/site-hosts '("marc-bowes.com" "www.marc-bowes.com"))

(defun +blog/parse-html-file (file)
  "Parse FILE as HTML and return the DOM."
  (with-temp-buffer
    (insert-file-contents file)
    (libxml-parse-html-region (point-min) (point-max))))

(defun +blog/parse-xml-file (file)
  "Parse FILE as XML and return the DOM."
  (with-temp-buffer
    (insert-file-contents file)
    (libxml-parse-xml-region (point-min) (point-max))))

(defun +blog/dom-collect-links (node skip-tags)
  "Collect all href/src URLs in NODE, skipping subtrees rooted at SKIP-TAGS."
  (let (urls)
    (cl-labels
        ((walk (n)
               (when (and (listp n) (symbolp (car-safe n)))
                 (unless (memq (dom-tag n) skip-tags)
                   (dolist (attr '(href src))
                     (let ((v (dom-attr n attr)))
                       (when v (push v urls))))
                   (dolist (child (dom-children n))
                     (walk child))))))
      (walk node))
    (nreverse urls)))

(defun +blog/url-host (url)
  "Return the lowercased host of URL, or nil if URL has no host."
  (when (string-match "\\`https?://\\([^/]+\\)" url)
    (downcase (match-string 1 url))))

(defun +blog/check-html (file)
  "Return a list of rule violations for HTML FILE."
  (let* ((dom (+blog/parse-html-file file))
         (urls (+blog/dom-collect-links dom '(pre code)))
         violations)
    (dolist (url urls)
      (cond
       ((string-match-p "\\`file:" url)
        (push (format "file: link: %s" url) violations))
       ((member (+blog/url-host url) +blog/site-hosts)
        (push (format "absolute self-link (use relative): %s" url) violations))))
    (nreverse violations)))

(defun +blog/check-rss (file)
  "Return a list of rule violations for RSS FILE.
RSS legitimately uses absolute marc-bowes.com URLs in <link>/<guid>;
the only forbidden pattern is `file:' references."
  (let* ((dom (+blog/parse-xml-file file))
         violations)
    (cl-labels
        ((walk (n)
               (when (listp n)
                 (dolist (child (dom-children n))
                   (cond
                    ((stringp child)
                     (when (string-match-p "file:/" child)
                       (push (format "file: reference in RSS: %s"
                                     (string-trim child))
                             violations)))
                    ((listp child)
                     (walk child)))))))
      (walk dom))
    (nreverse violations)))

(defun +blog/validate (pub-dir)
  "Run link-hygiene checks against generated files in PUB-DIR.
Signals an error (non-zero exit under doomscript) if any rule is violated."
  (let ((failures nil)
        (html-count 0))
    (dolist (file (directory-files pub-dir t "\\.html\\'"))
      (cl-incf html-count)
      (let ((problems (+blog/check-html file)))
        (when problems
          (push (cons file problems) failures))))
    (let ((rss (expand-file-name "rss.xml" pub-dir)))
      (when (file-exists-p rss)
        (let ((problems (+blog/check-rss rss)))
          (when problems
            (push (cons rss problems) failures)))))
    (if failures
        (progn
          (princ (format "validate: FAIL (%d files with violations)\n" (length failures)))
          (dolist (entry (nreverse failures))
            (let ((rel (file-relative-name (car entry) (file-name-directory pub-dir))))
              (dolist (p (cdr entry))
                (princ (format "  %s: %s\n" rel p)))))
          (error "Link-hygiene validation failed"))
      (princ (format "validate: OK (%d html files, rss.xml)\n" html-count)))))

;; https://writepermission.com/org-blogging-rss-feed.html

(defun +blog/org-rss-publish-to-rss (plist filename pub-dir)
  "Publish RSS with PLIST, only when FILENAME is 'rss.org'.
PUB-DIR is when the output will be placed."
  (if (equal "rss.org" (file-name-nondirectory filename))
      (org-rss-publish-to-rss plist filename pub-dir)))

(defun +blog/format-rss-feed (title list)
  "Generate RSS feed, as a string.
TITLE is the title of the RSS feed.  LIST is an internal
representation for the files to include, as returned by
`org-list-to-lisp'.  PROJECT is the current project."
  (concat "#+TITLE: " title "\n\n"
          (org-list-to-subtree list 1 '(:icount "" :istart ""))))

(defun +blog/format-rss-feed-entry (entry style project)
  "Format ENTRY for the RSS feed.
ENTRY is a file name.  STYLE is either 'list' or 'tree'.
PROJECT is the current project."
  (cond ((not (directory-name-p entry))
         (let* ((file (org-publish--expand-file-name entry project))
                (title (org-publish-find-title entry project))
                (date (format-time-string "%Y-%m-%d" (org-publish-find-date entry project)))
                (link (concat (file-name-sans-extension entry) ".html")))
           (with-temp-buffer
             (org-mode)
             (insert (format "* [[file:%s][%s]]\n" file title))
             (org-set-property "RSS_PERMALINK" link)
             (org-set-property "RSS_TITLE" title)
             (org-set-property "PUBDATE" date)
             (insert-file-contents file)
             (buffer-string)
             (goto-char (point-min))
             (forward-paragraph 3)
             (delete-region (point) (point-max))
             (buffer-string))
           ))
        ((eq style 'tree)
         ;; Return only last subdir.
         (file-name-nondirectory (directory-file-name entry)))
        (t entry)))

(setq org-publish-project-alist
      `(("blog"
         :base-directory "~/code/blog/src/org/content/"
         :publishing-function org-html-publish-to-html
         :publishing-directory "~/code/blog/generated/"
         :section-numbers nil
         :with-toc nil
         :html-head-include-default-style nil
         :html-head-include-scripts nil
         :html-preamble +blog/site-nav)
        ("blog-rss"
         :base-directory "~/code/blog/src/org/content/"
         :exclude ,(regexp-opt '("rss.org" "index.org" "404.org"))
         :publishing-function +blog/org-rss-publish-to-rss
         :publishing-directory "~/code/blog/generated/"
         :rss-extension "xml"
         :html-link-home "https://marc-bowes.com"
         :html-link-use-abs-url t
         :html-link-org-files-as-html t
         :auto-sitemap t
         :sitemap-filename "rss.org"
         :sitemap-title "marc-bowes.com"
         :sitemap-style list
         :sitemap-sort-files anti-chronologically
         :sitemap-function +blog/format-rss-feed
         :sitemap-format-entry +blog/format-rss-feed-entry)
        ("org-created"
         :base-directory "~/code/blog/src/org/content/images"
         :base-extension "jpg\\|gif\\|png\\|svg"
         :publishing-function org-publish-attachment
         :publishing-directory "~/code/blog/generated/images"
         )
        ("theme-assets"
         :base-directory "~/code/blog/content/assets/"
         :base-extension "css\\|js\\|png\\|jpg\\|gif\\|pdf\\|mp3\\|ogg\\|swf\\|woff2\\|txt"
         :publishing-directory "~/code/blog/generated/assets/"
         :recursive t
         :publishing-function org-publish-attachment
         )
        )
      )
