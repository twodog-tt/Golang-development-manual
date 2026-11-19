// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {ERC1967Proxy} from "@openzeppelin/contracts/proxy/ERC1967/ERC1967Proxy.sol";
import {CounterV1} from "../src/upgrade/CounterV1.sol";
import {CounterV2} from "../src/upgrade/CounterV2.sol";
import {TestBase} from "./TestBase.sol";

contract UpgradeTest is TestBase {
    CounterV1 implementation;
    CounterV1 proxy;

    function setUp() public {
        implementation = new CounterV1();
        proxy = CounterV1(
            address(
                new ERC1967Proxy(
                    address(implementation), abi.encodeCall(CounterV1.initialize, (address(this), 7))
                )
            )
        );
    }

    function testUpgradePreservesOwnerAndValue() public {
        CounterV2 next = new CounterV2();
        address originalProxy = address(proxy);
        proxy.upgradeToAndCall(address(next), "");
        CounterV2 upgraded = CounterV2(originalProxy);
        assertEq(upgraded.owner(), address(this));
        assertEq(upgraded.value(), 7);
        assertEq(upgraded.totalIncrements(), 0);
        upgraded.increment();
        assertEq(upgraded.value(), 8);
        assertEq(upgraded.totalIncrements(), 1);
    }

    function testUnauthorizedUpgradeRejected() public {
        CounterV2 next = new CounterV2();
        address attacker = address(0xBAD);
        vm.prank(attacker);
        vm.expectRevert(abi.encodeWithSignature("OwnableUnauthorizedAccount(address)", attacker));
        proxy.upgradeToAndCall(address(next), "");
    }

    function testImplementationAndProxyCannotBeReinitialized() public {
        vm.expectRevert(bytes4(keccak256("InvalidInitialization()")));
        implementation.initialize(address(this), 1);
        vm.expectRevert(bytes4(keccak256("InvalidInitialization()")));
        proxy.initialize(address(this), 1);
    }
}
