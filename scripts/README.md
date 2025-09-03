# VNC Automation Scripts

This directory contains the shell scripts used for VNC automation:

## Scripts Overview

### `starter.sh`
- Initializes VNC server on display :99
- Starts Openbox window manager
- Sets up clipboard utilities
- Cleans up old processes and locks

### `opner.sh` 
- Launches Firefox with 5 Perplexity.ai tabs
- Sets up tab mapping (Alt+1 through Alt+5)
- Configures incognito mode for clean sessions
- Uses GPT-5 model parameter

### `worker_prompter_v2.sh`
- Sends prompts to specific workers
- Uses clipboard transfer for efficiency
- Handles tab switching and prompt submission
- Includes error handling and timeouts

### `saver_proper.sh`
- Extracts responses from worker tabs
- Activates and focuses on correct windows
- Selects all content and copies to clipboard
- Handles window management

## Usage

These scripts are called automatically by the VNC Manager, but can be run manually for testing:

```bash
# Start VNC environment
./starter.sh

# Initialize Perplexity workers
./opner.sh

# Send prompt to worker 1
./worker_prompter_v2.sh 1 "Your prompt here"

# Get response from worker 1
./saver_proper.sh Searcher1
```

## Requirements

- Xvnc server
- Firefox browser
- xdotool for automation
- openbox window manager
- autocutsel for clipboard (optional)