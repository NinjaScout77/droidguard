# Page snapshot

```yaml
- generic [active] [ref=e1]:
  - generic [ref=e3]:
    - generic [ref=e5]:
      - img [ref=e7]
      - generic [ref=e9]:
        - heading "DroidGuard AI" [level=1] [ref=e10]
        - paragraph [ref=e11]: v2.0
    - generic [ref=e12]:
      - generic [ref=e13]:
        - heading "Login" [level=3] [ref=e14]
        - paragraph [ref=e15]: Sign in to your DroidGuard AI account
      - generic [ref=e17]:
        - generic [ref=e18]:
          - img [ref=e19]
          - generic [ref=e21]: Invalid email or password
        - generic [ref=e22]:
          - generic [ref=e23]: Email
          - textbox "you@example.com" [ref=e24]: test-1769518284382@example.com
        - generic [ref=e25]:
          - generic [ref=e26]: Password
          - textbox "Enter your password" [ref=e27]: WrongPassword123!
        - button "Sign In" [ref=e28] [cursor=pointer]
        - generic [ref=e29]:
          - text: Don't have an account?
          - link "Create one" [ref=e30] [cursor=pointer]:
            - /url: /register
    - paragraph [ref=e31]: DroidGuard AI v2.0 - Autonomous Android Security Testing
  - alert [ref=e32]
```