#!/usr/bin/env doomscript

(defcli! publish-blog ()
  ;; doomscript has already registered the modules and profile, but it skips
  ;; seeding the cache that `modulep!' reads (the generated init only does that
  ;; when interactive). Without it every `(modulep! +flag)' is nil: :doom compat
  ;; never loads +keybinds, so `define-key!' is void and vertico's config dies.
  (dolist (key (doom-module-list))
    (put (car key) (cdr key) (doom-module->context key)))
  (doom-startup)                 ; load your modules and user config

  (load "~/code/blog/publish.el")
  (require 'ob-ditaa)
  (setq org-ditaa-jar-path "/opt/homebrew/Cellar/ditaa/0.11.0_1/libexec/ditaa-0.11.0-standalone.jar")
  (org-publish-all t)            ; force: the timestamp cache doesn't know about deleted output
  (+blog/validate "~/code/blog/generated/")
)

(run! "publish-blog" (cdr (member "--" argv)))
