// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract TMT {
    address public admin;
    mapping(address => uint256) public citizenCredits;

    struct Project {
        uint256 budget;
        uint256 escrowBalance;
        bool verified;
        bool frozen;
        address contractor;
    }

    mapping(uint256 => Project) public projects;
    uint256 public projectCount;

    event CreditsMinted(address citizen, uint256 amount);
    event CreditsAllocated(address citizen, uint256 projectId, uint256 amount);
    event ProjectVerified(uint256 projectId);
    event ProjectFrozen(uint256 projectId);
    event FundsReleased(uint256 projectId, address contractor, uint256 amount);

    constructor() {
        admin = msg.sender;
    }

    function mintCredits(uint256 amount) public {
        citizenCredits[msg.sender] += amount;
        emit CreditsMinted(msg.sender, amount);
    }

    function createProject(address contractor, uint256 budget) public {
        require(msg.sender == admin, "only admin");
        projectCount++;
        projects[projectCount] = Project(budget, 0, false, false, contractor);
    }

    function allocateCredits(uint256 projectId, uint256 amount) public {
        require(citizenCredits[msg.sender] >= amount, "insufficient credits");
        Project storage p = projects[projectId];
        require(!p.frozen, "project frozen");

        citizenCredits[msg.sender] -= amount;
        p.escrowBalance += amount;

        emit CreditsAllocated(msg.sender, projectId, amount);
    }

    /// @dev Backend/forensic submitter (admin for demo) records pass/fail.
    function submitVerificationResult(uint256 projectId, bool success) public {
        require(msg.sender == admin, "only admin");

        Project storage p = projects[projectId];
        if (success) {
            require(!p.frozen, "already frozen");
            p.verified = true;
            emit ProjectVerified(projectId);
        } else {
            p.frozen = true;
            emit ProjectFrozen(projectId);
        }
    }

    function releaseFunds(uint256 projectId) public {
        Project storage p = projects[projectId];
        require(!p.frozen, "project frozen");
        require(p.verified, "not verified");
        require(p.escrowBalance > 0, "no escrow");

        uint256 amount = p.escrowBalance;
        p.escrowBalance = 0;

        emit FundsReleased(projectId, p.contractor, amount);
    }

    function getProject(uint256 projectId)
        public
        view
        returns (uint256, uint256, bool, bool, address)
    {
        Project memory p = projects[projectId];
        return (p.budget, p.escrowBalance, p.verified, p.frozen, p.contractor);
    }

    function getCreditBalance(address user) public view returns (uint256) {
        return citizenCredits[user];
    }
}

