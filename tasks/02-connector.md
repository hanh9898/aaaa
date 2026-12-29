# Step 2: the first real forge

**Read:** `docs/design-principles.md` (DP-2, DP-7, DP-8), the GitLab part of `docs/findings.md`.
**Needs from the owner:** GitHub or GitLab, a test repository, and a token with the narrowest scope that can comment.

## The protocol

Keep it to what the workflows use. Start from this and remove what step 2 does not need:

```python
class Forge(Protocol):
    def get_change(self, id: str) -> Change: ...      # pull request or merge request
    def list_comments(self, id: str) -> list[Comment]: ...
    def comment(self, id: str, body: str, place: Place | None, key: str) -> None: ...
```

`get_issue` arrives in step 3 and `open_draft` in step 4.

## Do

1. Check the forge's current API documentation for inline comments, pagination and token scopes. Record what differs from `docs/findings.md`.
2. Implement the connector. Server URL and certificate path come from config.
3. Hide the effect key in each comment, and skip keys that the bot itself already posted. Do not trust a key in someone else's comment.
4. Run the same test suite against `memory` and against recorded responses from the real forge.
5. With approval, run once on the test repository.

## Done when

- [ ] G-4 is 0, including a run that failed after posting half of its comments.
- [ ] No file in `core/` or `plugins/` names the forge.
- [ ] The model's process and tools never see the token.
