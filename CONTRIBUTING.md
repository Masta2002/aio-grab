### 🤝 Contributing

aio-grab is made by users for users, and every
contribution is welcome: there are no paid developers, only people who saw a problem and fixed it.

Pull requests are very welcome for:
- **Code:** bug fixes, support for more receivers and decoders
- **Testing:** reports from your receiver and image, with the picture and the output of grab (stderr, without `-q`)
- **Documentation:** corrections and additions to the README

Your contribution is very welcome! Follow these steps:

1. 🍴 Fork this repository
2. 🔄 Create a branch for your change (no spaces in the name)
3. 💻 Make your changes
4. ✅ Commit with a short title and a description of the problem and the fix
5. 📤 Push to your branch
6. 🔍 Open a pull request against `master`

---

### ⚖️ Legal Notice

> [!WARNING]
> When contributing to this project, you must agree that you have authored 100% of the content, that you have the necessary rights to the content and that the content you contribute may be provided under the project under the [LICENSE](LICENSE) file in the root directory of this source tree.

---

### ⚠️ Some general rules we follow

- Unix line ends (LF) and file modes: `.gitattributes`, the Hygiene and Normalize workflows take care of it
- English in the code: comments, log messages, identifiers
- C: keep the existing style; the images build grab with autotools for ARM, MIPS and SH4, also with old compilers and libraries
- Changes for one receiver stay limited to it (`stb_type`): most receivers can not be tested by the author of a change
- The options stay compatible: OpenWebif and plugins call grab with them. New options are fine, changed or removed ones are not. An old grab stops at an unknown option, so callers have to be prepared for that
- The exit code is 0 only when a complete picture was written
- What works without a receiver (options, file formats, the OSD) gets a test in `.github/ci/test_grab.py`
- Code taken from another fork names its origin (repository and commit) in the commit message
- No foreign keys, tokens or configuration files in the repository

---

### 🔧 Code Review

All submissions, including submissions by project members, require review. We use GitHub pull
requests for this purpose. Consult the [GitHub Help](https://help.github.com/en/github/collaborating-with-issues-and-pull-requests/about-pull-request-reviews)
for more information on pull request reviews.

Here are some general guidelines to follow when submitting a pull request:

- **Reply to comments.** If a reviewer asks for changes, reply to each
  (and every) comment with discussion or follow up questions, or let the reviewer know
  that you have addressed their concerns ("done").
- **Be patient.** Reviewing PRs takes time. If a reviewer hasn't responded in a week or so,
  feel free to ping them. If you are a reviewer and you need more time to review a PR, please
  let the submitter know.
- **Be kind.** Remember that everyone involved in the project is a human being. Be kind and
  respectful in your comments and reviews.
- **Be open to feedback.** If a reviewer asks for changes, be open to their feedback. Remember that
  the goal is to improve the project, and feedback is an important part of that process.
- **Say what you tested.** Receiver, image, the options and the kind of video (codec, resolution, live TV or IPTV).

---

See also the [Code of Conduct](CODE_OF_CONDUCT.md).
