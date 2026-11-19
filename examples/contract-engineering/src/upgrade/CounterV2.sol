// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {CounterV1} from "./CounterV1.sol";

contract CounterV2 is CounterV1 {
    uint256 public totalIncrements;

    function increment() external onlyOwner {
        value++;
        totalIncrements++;
    }
}
