# COMP3011_Coursework2
Coursework 2: Search Engine Tool

## Assignment Guidance
In this assignment, you will develop a search tool that can:
a) Crawl the pages of a website
b) Create an inverted index of all word occurrences in the pages of the website
c) Allow the user to find pages containing certain search terms 

Target website:
``https://quotes.toscrape.com/``
This website contains a collection of common quotes and is purpose-built to help people learn web scraping

## Importance Requirements
- Politeness Window: You must observe a politeness window ofat least 6 seconds between successive requests to the website.
- Inverted Index: An inverted index that stores statistics (e.g. frequency, position, etc) of each word in each page must be created by the tool as it crawls the pages of the website.
- Case Sensitivity: For simplicity, assume that the search is not case sensitive, so ’Good’ is the same word as ’good’.

## Technical requirements
You should use Python to implement the search tool. It is recommended that you use:
- Requests library - for composing http requests
- Beautiful soup library - to parse html pages

## CLI
The search tool must have a command-line interface (shell) and provide
the following commands:
- build
  - This command instructs the search tool to crawl the website, build the index, and save the resulting index into the file system. For simplicity, you can save the entire index to a single file.
- load
  - This command loads the index from the file system. Obviously, this command will only work if the index has been created previously with the ’build’ command
- print
  - This command prints the inverted index for a particular word. The following example will print the inverted index for the word ’nonsense’
  - ``> print nonsense``
- find
  - This command is used to find a given query phrase in the inverted index and returns a list of all pages that contain it. The first example will return a list of all pages containing the word ’indifference’. The second example will return all pages containing the words ’good’ and ’friends’.
  - ``> find indifference``
  - ``> find good friends``

## Key Implementation Tips
- Test Incrementally - Build and test each component (crawler, indexer, search) separately before integration
- Write tests as you go - Don’t leave testing until the end – build your test suite alongside your implementation;
- Commit regularly - Make frequent Git commits with meaningful messages to demonstrate your development process;
- Handle errors gracefully - Network requests can fail; implement appropriate error handling
- Document your code - Clear comments and docstrings will help when creating your video explanation;
- Respect the politeness window - Always wait at least 6 seconds between requests;
- Choose appropriate data structures - Consider efficiency for both indexing and searching operations


## Assessment Criteria

| Criteria | Description | weighting |
| :--- | :--- | :--- |
| Crawling Implementation | Successfully crawls all pages, respects politeness window, handles errors | 10% |
| Indexing Implementation | Creates correct inverted index with word statistics | 10% |
| Storage & Retrieval (build/load commands) | Saves and loads index correctly from file system | 8% |
| Search Functionality (print/find commands) | Correctly implements print and find commands for single and multi-word queries | 12% |
| Testing & Test Coverage | Comprehensive test suite covering edge cases, documented test strategy | 20% |
| Code Quality & Documentation | Clear code structure, appropriate data structures, inline comments, README | 10% |
| Version Control & Git Practices | Regular commits with meaningful messages, demonstrates incremental development | 5% |
| Video Demonstration Quality | Clear presentation, well-structured, covers all required componenets, good timing | 10% |
| GenAI Critical Evaluation | Thoughtful reflection, specific examples, learning insights  | 15% |
| Total | | 100% |


## Expectations for highest marks
Exceptional implementation demonstrating deep understanding and innovation
- Advanced features beyond requirements (e.g., TF-IDF ranking, advanced query processing, query suggestions)
- Highly optimised algorithms with complexity analysis and benchmarking
- Professional-grade test suite with extensive coverage, mocking, and automated testing pipeline
- Professional Git workflow with semantic commits, tags/releases, and branching strategy
- Outstanding video: engaging presentation, demonstrates mastery, discusses algorithmic trade-offs
- Sophisticated GenAI evaluation showing critical thinking about AI’s role in software development, discusses ethical considerations or learning implications
- Publication-quality code: exemplary structure, comprehensive documentation, type hints, docstrings
- Professional README comparable to open-source projects
- Evidence of research into search engine algorithms and modern practices
- (90–100): Novel contributions or particularly creative solutions to challenges

