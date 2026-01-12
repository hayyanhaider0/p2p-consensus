# P2P Oral Message Node

A peer-to-peer consensus algorithm implementing the Byzantine Generals Problem with Oral Messages algorithm.

## How to run

To run the program, there are 2 ways:

1. Default port:

```bash
python node.py
```

2. Specify port:

```bash
python node.py <port>
```

Either way, the web port will be 2 less than the port. Say the port is 10000, the web port will be 9998.

## Local Testing

To test these nodes locally, the instructions are provided in `node.py` and `utils/state.py`.
A few lines need to be commented and uncommented. You will need to add at least 1 well-known peer (a peer that already exists and is running) to the peer list in utils/state.py to run the system.

Then, you need to run the default node, and a bunch of nodes on different ports. The default node will show up as 'Main' in the web client.

1. Run the default node:

```bash
python node.py
```

2. Run other nodes (on different terminals):

```bash
python node.py 10000
```

```bash
python node.py 20000
```

```bash
python node.py 30000
```

```bash
python node.py 40000
```

## Accessing the Web Interface

The default node's web interface will be at `localhost:43521`. The command line will also log port details.
If you're running nodes on specified ports, their web interface will be running at `localhost:<port - 2>`. So,
if your node is running on port 10000, the web interface would be at `localhost:9998`.

## Details

### Running a Consensus

On the web interface, there is a `Run Consensus` section. This is where you will input a word that will be committed to your database, and a conensus message will be send to a random sample of peers. The number of peers will be decided by the algorithm to not overload the server with messages.

> Note: If you are lying and want to run a consensus, you still need to input a "correct" word in the `Run Consensus` section's input. This is because the server sends half the nodes this "correct" value, and the other half the lie value.

### Other Features

There are 4 sections on the web interface. These include:

1. Peers: The list of known peers.
2. Words: The current database of words.
3. Run Consensus: An index selector and word input to run a consensus.
4. Honesty: Allows the node to speak the truth or lie with a specific word.

---
