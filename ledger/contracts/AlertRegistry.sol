pragma solidity 0.8.28;

contract AlertRegistry {
    mapping(address => bool) public isBank;
    mapping(bytes32 => mapping(address => bool)) public flagged;
    mapping(bytes32 => uint256) public alertCount;
    mapping(bytes32 => uint256) public anchoredAt;

    event AlertPublished(bytes32 indexed accountHash, address indexed bank, uint256 time);
    event AlertWithdrawn(bytes32 indexed accountHash, address indexed bank, uint256 time);
    event EvidenceAnchored(uint256 indexed caseId, bytes32 indexed fingerprint, address indexed bank, uint256 time);

    constructor(address[] memory banks) {
        for (uint256 i = 0; i < banks.length; i++) {
            isBank[banks[i]] = true;
        }
    }

    modifier onlyBank() {
        require(isBank[msg.sender], "not a registered bank");
        _;
    }

    function publishAlert(bytes32 accountHash) external onlyBank {
        if (!flagged[accountHash][msg.sender]) {
            flagged[accountHash][msg.sender] = true;
            alertCount[accountHash] += 1;
            emit AlertPublished(accountHash, msg.sender, block.timestamp);
        }
    }

    function withdrawAlert(bytes32 accountHash) external onlyBank {
        if (flagged[accountHash][msg.sender]) {
            flagged[accountHash][msg.sender] = false;
            alertCount[accountHash] -= 1;
            emit AlertWithdrawn(accountHash, msg.sender, block.timestamp);
        }
    }

    function anchorEvidence(uint256 caseId, bytes32 fingerprint) external onlyBank {
        require(anchoredAt[fingerprint] == 0, "already anchored");
        anchoredAt[fingerprint] = block.timestamp;
        emit EvidenceAnchored(caseId, fingerprint, msg.sender, block.timestamp);
    }
}
