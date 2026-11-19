// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {ShareVault} from "../src/ShareVault.sol";
import {TestBase} from "./TestBase.sol";

contract TeachingAsset is ERC20 {
    constructor() ERC20("Teaching Asset", "TAS") {}

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }
}

contract ShareVaultTest is TestBase {
    TeachingAsset asset;
    ShareVault vault;
    address constant ALICE = address(0xA11CE);
    address constant BOB = address(0xB0B);

    function setUp() public {
        asset = new TeachingAsset();
        vault = new ShareVault(asset);
        asset.mint(ALICE, 1000 ether);
        asset.mint(BOB, 1000 ether);
        vm.prank(ALICE);
        asset.approve(address(vault), type(uint256).max);
        vm.prank(BOB);
        asset.approve(address(vault), type(uint256).max);
    }

    function testDonationChangesPriceWithoutMintingShares() public {
        vm.prank(ALICE);
        uint256 shares = vault.deposit(100 ether, ALICE);
        vm.prank(BOB);
        asset.transfer(address(vault), 50 ether);
        assertEq(vault.totalSupply(), shares);
        assertEq(vault.totalAssets(), 150 ether);
        assertTrue(vault.convertToAssets(shares) > 100 ether);
    }

    function testVirtualSharesPreventZeroShareVictimDepositInDonationScenario() public {
        vm.startPrank(ALICE);
        uint256 attackerShares = vault.deposit(1, ALICE);
        asset.transfer(address(vault), 1000);
        vm.stopPrank();
        vm.prank(BOB);
        uint256 victimShares = vault.deposit(100, BOB);
        assertTrue(victimShares > 0);
        vm.prank(ALICE);
        uint256 recovered = vault.redeem(attackerShares, ALICE, ALICE);
        assertTrue(recovered <= 1001);
        assertTrue(vault.convertToAssets(victimShares) <= vault.totalAssets());
    }

    function testFuzz_DepositRedeemDoesNotCreateAssets(uint96 raw) public {
        uint256 amount = uint256(raw) % 100 ether + 1;
        uint256 beforeBalance = asset.balanceOf(ALICE);
        vm.startPrank(ALICE);
        uint256 shares = vault.deposit(amount, ALICE);
        uint256 redeemed = vault.redeem(shares, ALICE, ALICE);
        vm.stopPrank();
        assertTrue(redeemed <= amount);
        assertTrue(asset.balanceOf(ALICE) <= beforeBalance);
        assertEq(vault.totalSupply(), 0);
    }

    function testPreviewWithdrawRoundsSharesUp() public {
        vm.prank(ALICE);
        vault.deposit(3, ALICE);
        vm.prank(BOB);
        asset.transfer(address(vault), 1);
        uint256 sharesToBurn = vault.previewWithdraw(1);
        uint256 sharesFloor = vault.convertToShares(1);
        assertTrue(sharesToBurn >= sharesFloor);
        vm.prank(ALICE);
        uint256 burned = vault.withdraw(1, ALICE, ALICE);
        assertEq(burned, sharesToBurn);
    }
}
