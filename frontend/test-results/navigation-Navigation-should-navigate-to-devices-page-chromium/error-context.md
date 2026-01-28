# Page snapshot

```yaml
- generic [active] [ref=e1]:
  - alert [ref=e2]
  - generic [ref=e4]:
    - generic [ref=e6]:
      - img [ref=e8]
      - generic [ref=e10]:
        - heading "DroidGuard AI" [level=1] [ref=e11]
        - paragraph [ref=e12]: v2.0
    - generic [ref=e13]:
      - generic [ref=e14]:
        - heading "Login" [level=3] [ref=e15]
        - paragraph [ref=e16]: Sign in to your DroidGuard AI account
      - generic [ref=e18]:
        - generic [ref=e19]:
          - generic [ref=e20]: Email
          - textbox "you@example.com" [ref=e21]
        - generic [ref=e22]:
          - generic [ref=e23]: Password
          - textbox "Enter your password" [ref=e24]
        - button "Sign In" [ref=e25] [cursor=pointer]
        - generic [ref=e26]:
          - text: Don't have an account?
          - link "Create one" [ref=e27] [cursor=pointer]:
            - /url: /register
    - paragraph [ref=e28]: DroidGuard AI v2.0 - Autonomous Android Security Testing
```