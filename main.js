/**
 * Creates an XML HTTP request and sends it accordingly.
 * @param {*} method - HTTP method.
 * @param {*} url - Endpoint URL.
 * @param {*} body - Request body.
 * @returns The created request.
 */
function createRequest(method, url, body = null) {
	let request = new XMLHttpRequest()
	request.open(method, url)
	if (body) {
		request.setRequestHeader("Content-Type", "application/x-www-form-urlencoded")
		request.send(body)
	} else {
		request.send()
	}
	return request
}

// Gets the peer list, and renders it.
function getPeers() {
	const request = createRequest("GET", "/api/peers")
	const peerList = document.getElementById("peer-list")

	request.onload = () => {
		if (request.status === 200) {
			const response = JSON.parse(request.responseText)
			const peers = response.peers
			peerList.innerHTML = ""

			if (peers.length > 0) {
				peers.forEach((peer) => {
					const span = document.createElement("span")
					span.classList.add("peer-container")

					const detailsDiv = document.createElement("div")
					detailsDiv.classList.add("peer-details")

					const peerName = document.createElement("p")
					peerName.textContent = peer.name

					const peerHostPort = document.createElement("p")
					peerHostPort.textContent = `${peer.host}:${peer.port}`

					detailsDiv.appendChild(peerName)
					detailsDiv.appendChild(peerHostPort)

					const peerLastMsg = document.createElement("p")
					peerLastMsg.classList.add("last-message")
					peerLastMsg.textContent = peer.last_message ? `${peer.last_message}` : "No consensus yet"

					span.appendChild(detailsDiv)
					span.appendChild(peerLastMsg)
					peerList.appendChild(span)
				})
			} else {
				peerList.innerHTML = `<span class='peer-container'><p>No peers found.</p></span>`
			}
		} else {
			peerList.innerHTML = "<span class='peer-container'><p>Error fetching peers.</p></span>"
		}
	}
}

// Gets the word database and renders it.
function getWords() {
	const request = createRequest("GET", "/api/words")
	request.onload = () => {
		if (request.status === 200) {
			const response = JSON.parse(request.responseText)
			const words = response.words

			if (words.length > 0) {
				words.forEach((word, index) => {
					const wordContainer = document.getElementById(`word-${index}`)
					wordContainer.innerText = word
				})
			}
		}
	}
}

// Runs a consensus on the word that is input by the user.
function runConsensus() {
	const selectedIndexButton = document.querySelector(".index-button.selected")
	const wordInput = document.getElementById("word-input")

	if (selectedIndexButton && wordInput) {
		const index = selectedIndexButton.textContent
		const word = wordInput.value.trim()
		const consensusStatusContainer = document.getElementById("consensus-status-container")

		if (word) {
			const body = `index=${encodeURIComponent(index)}&word=${encodeURIComponent(word)}`
			const request = createRequest("POST", "/api/consensus", body)

			request.onload = () => {
				if (request.status === 200) {
					wordInput.value = ""
					consensusStatusContainer.innerHTML = "<p class='success'>Consensus run successfully.</p>"
					setTimeout(() => {
						consensusStatusContainer.innerHTML = ""
					}, 3000)
				}
			}
		} else {
			consensusStatusContainer.innerHTML = "<p class='error'>Please enter a valid word.</p>"
		}
	}
}

// The node speaks the truth about what it is sending/receiving.
function truth() {
	const lieContainer = document.getElementById("lie-container")
	const lieButton = document.getElementById("lie-button")
	const truthButton = document.getElementById("truth-button")

	if (truthButton.classList.contains("selected")) return

	const request = createRequest("POST", "/api/lie", "word=")
	truthButton.classList.add("loading")
	request.onload = () => {
		if (request.status === 200) {
			lieContainer.classList.add("hidden")
			truthButton.classList.remove("loading")
			lieButton.classList.remove("selected")
			truthButton.classList.add("selected")
			document.getElementById("honesty-status-container").innerHTML = ""
		}
	}
}

// Shows the lie input and submit buttons.
function showLieInput() {
	const lieContainer = document.getElementById("lie-container")
	const lieButton = document.getElementById("lie-button")
	const truthButton = document.getElementById("truth-button")

	if (lieButton.classList.contains("selected")) return

	truthButton.classList.remove("selected")
	lieButton.classList.add("selected")
	lieContainer.classList.remove("hidden")
	document.getElementById("honesty-status-container").innerHTML = ""
}

// Sends the lie word to the node.
function submitLie() {
	const lieInput = document.getElementById("lie-input")
	const word = lieInput.value.trim()

	if (!word) {
		document.getElementById("honesty-status-container").innerHTML =
			"<p class='error'>Please enter a valid word to lie with.</p>"
		return
	}

	const submitLieButton = document.getElementById("submit-lie-button")
	submitLieButton.classList.add("loading")

	const request = createRequest("POST", "/api/lie", `word=${encodeURIComponent(word)}`)
	request.onload = () => {
		submitLieButton.classList.remove("loading")
		if (request.status === 200) {
			document.getElementById(
				"honesty-status-container"
			).innerHTML = `<p class='success'>Lying with "${word}"</p>`
			lieInput.value = ""
		} else {
			document.getElementById(
				"honesty-status-container"
			).innerHTML = `<p class='error'>Failed to lie.</p>`
		}
	}
}

// Poll for peer and word lists.
setInterval(() => {
	getPeers()
	getWords()
}, 5000)

// Attaches the event listeners for the consensus section.
function attachConsensusHandler() {
	const indexButtons = document.querySelectorAll(".index-button")
	indexButtons.forEach((button) => {
		button.addEventListener("click", () => {
			indexButtons.forEach((btn) => btn.classList.remove("selected"))
			button.classList.add("selected")
		})
	})

	const wordInput = document.getElementById("word-input")
	wordInput.addEventListener("keydown", (event) => {
		if (event.key === " ") {
			event.preventDefault()
		}
	})

	const runConsensusButton = document.getElementById("run-consensus-button")
	runConsensusButton.addEventListener("click", runConsensus)
}

// Attaches the event listeners for the honesty section.
function attachTruthHandler() {
	const truthButton = document.getElementById("truth-button")
	const lieButton = document.getElementById("lie-button")
	const submitLieButton = document.getElementById("submit-lie-button")

	truthButton.addEventListener("click", truth)
	lieButton.addEventListener("click", showLieInput)
	submitLieButton.addEventListener("click", submitLie)
}

attachConsensusHandler()
attachTruthHandler()

// Initial load
getPeers()
getWords()
